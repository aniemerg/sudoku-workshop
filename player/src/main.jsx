import React, { useEffect, useMemo, useRef, useState, lazy, Suspense } from "react";
import { createRoot } from "react-dom/client";
import { CheckCircle2, Clock3, Eraser, FileDown, FileUp, HelpCircle, Maximize2, Menu, Palette, Pause, Play, Redo2, RotateCcw, Save, Settings, Undo2 } from "lucide-react";
import "./styles.css";
import "./lab.css";
import { toLegacy, appearanceFromLegacy, semanticKey, toCanonicalEntries, toCanonicalMarks, notifyParent } from "./lab-adapter.mjs";
import { ArtworkLayer, CellBackgrounds, GridLines, FogOverlay, boundaryPaths } from "./puzzle-art.jsx";
import { designFor, proofPadding } from "./geometry.mjs";
const DesignStudio = lazy(() => import("./studio.jsx").then(module => ({ default: module.DesignStudio })));

const SIZE = 9;
const CELLS = Array.from({ length: SIZE * SIZE }, (_, index) => ({
  index,
  row: Math.floor(index / SIZE),
  col: index % SIZE,
}));

const colorSwatches = ["#ffffff", "#f8d7da", "#ffe8a1", "#c8ead3", "#cfe8ff", "#dac7ff", "#ffd3ed", "#ffd8a8", "#d9d9d9"];
const emptySolveState = { digits: {}, centerNotes: {}, cornerNotes: {}, colors: {} };
const defaultSettings = { showPeerHighlights: false };
const entryModeLabels = {
  digit: "Normal",
  center: "Center",
  corner: "Corner",
  color: "Color",
};
function cellKey(row, col) {
  return `${row},${col}`;
}

function peersOf(row, col) {
  const boxRow = Math.floor(row / 3) * 3;
  const boxCol = Math.floor(col / 3) * 3;
  const peers = new Set();
  for (let i = 0; i < SIZE; i += 1) {
    peers.add(cellKey(row, i));
    peers.add(cellKey(i, col));
  }
  for (let r = boxRow; r < boxRow + 3; r += 1) {
    for (let c = boxCol; c < boxCol + 3; c += 1) peers.add(cellKey(r, c));
  }
  peers.delete(cellKey(row, col));
  return peers;
}

function parseGivenGrid(grid) {
  const map = new Map();
  grid.forEach((line, row) => {
    [...line].forEach((char, col) => {
      if (/[1-9]/.test(char)) map.set(cellKey(row, col), char);
    });
  });
  return map;
}

function parseSolutionGrid(grid = []) {
  const map = new Map();
  grid.forEach((line, row) => {
    [...line].forEach((char, col) => {
      if (/[1-9]/.test(char)) map.set(cellKey(row, col), char);
    });
  });
  return map;
}

function normalizeCellRef(ref) {
  if (Array.isArray(ref)) return cellKey(ref[0] - 1, ref[1] - 1);
  const match = String(ref).match(/^r([1-9])c([1-9])$/i);
  if (!match) return null;
  return cellKey(Number(match[1]) - 1, Number(match[2]) - 1);
}

function normalizeCellKey(ref) {
  if (typeof ref === "string" && /^[0-8],[0-8]$/.test(ref)) return ref;
  return normalizeCellRef(ref);
}

function cellCenter(row, col) {
  return { x: col * 100 + 50, y: row * 100 + 50 };
}

function coordsFromKey(key) {
  return key.split(",").map(Number);
}

function normalizeSolveState(state = {}) {
  const next = { digits: {}, centerNotes: {}, cornerNotes: {}, colors: {} };
  for (const [key, value] of Object.entries(state.digits || {})) {
    const cell = normalizeCellKey(key);
    if (cell && /^[1-9]$/.test(String(value))) next.digits[cell] = String(value);
  }
  for (const group of ["centerNotes", "cornerNotes"]) {
    for (const [key, values] of Object.entries(state[group] || {})) {
      const cell = normalizeCellKey(key);
      const notes = Array.isArray(values) ? values.map(String).filter((value) => /^[1-9]$/.test(value)) : [];
      if (cell && notes.length) next[group][cell] = [...new Set(notes)].sort();
    }
  }
  for (const [key, value] of Object.entries(state.colors || {})) {
    const cell = normalizeCellKey(key);
    if (cell && typeof value === "string") next.colors[cell] = value;
  }
  return next;
}

function readStoredSolveState(storageKey, fallback = emptySolveState) {
  try {
    const stored = window.localStorage.getItem(storageKey);
    return stored ? normalizeSolveState(JSON.parse(stored)) : fallback;
  } catch {
    return fallback;
  }
}

function readStoredTimerState(storageKey) {
  try {
    const stored = window.localStorage.getItem(storageKey);
    const parsed = stored ? JSON.parse(stored) : null;
    if (!parsed || typeof parsed.elapsedMs !== "number") throw new Error("Invalid timer");
    return {
      elapsedMs: Math.max(0, parsed.elapsedMs),
      running: parsed.running !== false,
      lastStartedAt: parsed.running === false ? null : Date.now(),
    };
  } catch {
    return { elapsedMs: 0, running: true, lastStartedAt: Date.now() };
  }
}

function readStoredSettings(storageKey) {
  try {
    const stored = window.localStorage.getItem(storageKey);
    return stored ? { ...defaultSettings, ...JSON.parse(stored) } : defaultSettings;
  } catch {
    return defaultSettings;
  }
}

function toggleListValue(values = [], value) {
  const next = new Set(values);
  if (next.has(value)) next.delete(value);
  else next.add(value);
  return [...next].sort();
}

function downloadJson(filename, data) {
  const blob = new Blob([`${JSON.stringify(data, null, 2)}\n`], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

function encodeStateCode(payload) {
  const json = JSON.stringify(payload);
  const encoded = window.btoa(unescape(encodeURIComponent(json)));
  return encoded.replaceAll("+", "-").replaceAll("/", "_").replace(/=+$/u, "");
}

function decodeStateCode(code) {
  const compact = String(code || "").trim().replaceAll("-", "+").replaceAll("_", "/");
  const padded = compact.padEnd(Math.ceil(compact.length / 4) * 4, "=");
  return JSON.parse(decodeURIComponent(escape(window.atob(padded))));
}

function stateCodeFromHash() {
  const hash = window.location.hash.replace(/^#/u, "");
  const params = new URLSearchParams(hash);
  return params.get("state");
}

function App() {
  const [canonical,setCanonical] = useState(null);
  const [loadError,setLoadError] = useState("");
  const [view,setView] = useState(() => new URLSearchParams(location.search).get("view") === "studio" ? "studio" : "player");
  const [paintPuzzle,setPaintPuzzle] = useState(null);
  const latestSolveRef=useRef(null);
  const [bridgeToken,setBridgeToken]=useState(null);
  const [presentation,setPresentation]=useState({readOnly:false,key:'personal'});
  const tokenRef=useRef(null);
  const embedded = new URLSearchParams(location.search).get("embed") === "1";
  const sourceRef=useRef(null);
  useEffect(()=>{
    let active=true,receivedMessage=false;
    const load=(source,nextView,solveState,token,present)=>{toLegacy(source);setPresentation({readOnly:present?.readOnly===true,key:String(present?.key||'personal'),focus:Array.isArray(present?.focus)?present.focus:[]});sourceRef.current=source;tokenRef.current=token;setBridgeToken(token);setCanonical(source);latestSolveRef.current=solveState||null;setPaintPuzzle(null);setLoadError("");if(nextView)setView(nextView==='studio'?'studio':'player');};
    const onMessage=event=>{if(event.origin!==location.origin||event.source!==window.parent||event.data?.type!=="sw:load")return;try{receivedMessage=true;load(event.data.puzzle,event.data.view,event.data.solveState,event.data.token,event.data.presentation);}catch(error){setLoadError(error.message);}};
    window.addEventListener("message",onMessage);
    notifyParent({type:"sw:ready"});
    const id=new URLSearchParams(location.search).get("id")||"atelier-easy-sundial";
    fetch("/api/puzzle/"+encodeURIComponent(id),{cache:"no-store"}).then(r=>{if(!r.ok)throw Error("Puzzle could not be loaded.");return r.json();}).then(p=>{if(active&&!receivedMessage)load(p);}).catch(e=>{if(active&&!receivedMessage)setLoadError(e.message);});
    return()=>{active=false;window.removeEventListener("message",onMessage);};
  },[]);
  useEffect(()=>{
    if(!canonical)return;
    const url=new URL(location.href);url.searchParams.set("id",canonical.id);url.searchParams.set("view",view);
    window.history.replaceState(null,"",url.pathname+url.search+url.hash);
  },[canonical?.id,view]);
  function changeView(next){setView(next);notifyParent({type:"sw:view",view:next,id:sourceRef.current?.id,token:tokenRef.current});}
  function changeAppearance(next){
    const source=sourceRef.current;
    const appearance=appearanceFromLegacy(next,source);
    if(JSON.stringify(appearance)===JSON.stringify(source.appearance||{}))return toLegacy(source);
    const updated={...source,appearance};sourceRef.current=updated;setCanonical(updated);
    const normalized=toLegacy(updated);setPaintPuzzle(normalized);
    notifyParent({type:"sw:appearance",id:source.id,appearance,token:tokenRef.current});
    return normalized;
  }
  if(loadError||!canonical)return <main className="loading-panel"><h1>Sudoku Workshop</h1><p>{loadError||"Opening the puzzle…"}</p></main>;
  const puzzle={...(paintPuzzle||toLegacy(canonical))}, key=canonical.id+":"+semanticKey(canonical)+":"+presentation.key;
  delete puzzle.initialState;
  if(view!=="studio"&&latestSolveRef.current)puzzle.initialState=latestSolveRef.current;
  return <div className={embedded?"lab-embedded":"lab-standalone"}>
    {!embedded&&<div className="lab-return"><a href={"/?puzzle="+encodeURIComponent(canonical.id)}>← All puzzles</a><span>Sudoku Workshop</span></div>}
    {view === "studio" ? <Suspense fallback={<main className="loading-panel">Opening the design studio…</main>}><DesignStudio key={key} initialPuzzle={puzzle} labMode embedded={embedded} onAppearanceChange={changeAppearance} onPlay={(next)=>{setPaintPuzzle(next);changeView("player");}} /></Suspense>
      : <PuzzlePlayer key={key} puzzle={puzzle} canonical={canonical} bridgeToken={bridgeToken} presentation={presentation} onStateChange={state=>{latestSolveRef.current=state;}} onDesign={()=>changeView("studio")} />}
  </div>;
}

function PuzzlePlayer({ puzzle, canonical, bridgeToken, presentation, onStateChange, onDesign }) {
  const readOnly=presentation?.readOnly===true;
  const storageKey = `sudoku-workshop:${puzzle.id}:${semanticKey(canonical)}:solve-state`;
  const timerKey = `sudoku-workshop:${puzzle.id}:${semanticKey(canonical)}:timer`;
  const settingsKey = `sudoku-workshop:${puzzle.id}:settings`;
  const givens = useMemo(() => parseGivenGrid(puzzle.grid), []);
  const solution = useMemo(() => parseSolutionGrid(puzzle.solution), []);
  const initialSolveState = useMemo(() => normalizeSolveState(puzzle.initialState), [puzzle.initialState]);
  const [selectedCells, setSelectedCells] = useState(()=>presentation?.focus?.map(normalizeCellKey).filter(Boolean).length ? presentation.focus.map(normalizeCellKey).filter(Boolean) : ["4,4"]);
  const [solveState, setSolveState] = useState(() => puzzle.initialState != null ? initialSolveState : readStoredSolveState(storageKey, initialSolveState));
  const [timerState, setTimerState] = useState(() => readOnly ? {elapsedMs:0,running:false,lastStartedAt:null} : readStoredTimerState(timerKey));
  const [now, setNow] = useState(() => Date.now());
  const [history, setHistory] = useState([]);
  const [future, setFuture] = useState([]);
  const [entryMode, setEntryMode] = useState("digit");
  const [activeColor, setActiveColor] = useState(colorSwatches[2]);
  const [settings, setSettings] = useState(() => readStoredSettings(settingsKey));
  const [checkResult, setCheckResult] = useState(null);
  const [labCheck,setLabCheck]=useState("");
  const [checking,setChecking]=useState(false);
  const solveSnapshot=useRef("");
  const [openPanel, setOpenPanel] = useState(null);
  const [stateCode, setStateCode] = useState("");
  const [stateLink, setStateLink] = useState("");
  const hashStateApplied = useRef(false);
  const dragSelection = useRef(null);
  const appShell = useRef(null);

  const primarySelected = selectedCells.at(-1) || "4,4";
  const selectedSet = useMemo(() => new Set(selectedCells), [selectedCells]);
  const [selectedRow, selectedCol] = coordsFromKey(primarySelected);
  const peers = useMemo(() => peersOf(selectedRow, selectedCol), [primarySelected]);
  const selectedValue = givens.get(primarySelected) || solveState.digits[primarySelected];
  const conflicts = useMemo(() => findConflicts(givens, solveState.digits), [givens, solveState.digits]);
  const digitCounts = useMemo(() => countDigits(givens, solveState.digits), [givens, solveState.digits]);
  const rules = useMemo(() => normalizeRules(puzzle.rules), [puzzle.rules]);
  const hiddenFogCells = useMemo(() => hiddenFogCellKeys(puzzle.fog, givens, solution, solveState.digits), [puzzle.fog, givens, solution, solveState.digits]);
  const elapsedMs = timerState.elapsedMs + (timerState.running ? Math.max(0, now - timerState.lastStartedAt) : 0);

  useEffect(() => {
    if (readOnly) return;
    try {
      window.localStorage.setItem(storageKey, JSON.stringify(solveState));
    } catch {
      // Local persistence is a convenience only; static puzzle play still works without it.
    }
    solveSnapshot.current=JSON.stringify(solveState);
    onStateChange(solveState);
    notifyParent({type:"sw:solve-state",id:puzzle.id,semanticKey:semanticKey(canonical),token:bridgeToken,entries:toCanonicalEntries(solveState),centerNotes:toCanonicalMarks(solveState.centerNotes),cornerNotes:toCanonicalMarks(solveState.cornerNotes),colors:toCanonicalMarks(solveState.colors)});
    setLabCheck("");
  }, [solveState, storageKey]);

  useEffect(() => {
    try {
      window.localStorage.setItem(settingsKey, JSON.stringify(settings));
    } catch {
      // Settings persistence is a convenience only.
    }
  }, [settings, settingsKey]);

  useEffect(() => {
    if (!timerState.running) return undefined;
    const id = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [timerState.running]);

  useEffect(() => {
    if (readOnly) return;
    try {
      window.localStorage.setItem(timerKey, JSON.stringify({
        elapsedMs,
        running: timerState.running,
        lastStartedAt: timerState.running ? now : null,
      }));
    } catch {
      // Timer persistence is a convenience only.
    }
  }, [elapsedMs, timerState.running, now, timerKey]);

  useEffect(() => {
    if (readOnly || hashStateApplied.current) return;
    const code = stateCodeFromHash();
    if (!code) return;
    hashStateApplied.current = true;
    try {
      setStateCode(code);
      applySolveStatePayload(decodeStateCode(code));
      setOpenPanel("settings");
    } catch {
      window.alert("The solve-state code in this link is not valid.");
    }
  }, []);

  function commitSolveState(updater) {
    if (readOnly) return;
    setSolveState((current) => {
      const next = updater(current);
      if (JSON.stringify(next) === JSON.stringify(current)) return current;
      setCheckResult(null);
      setHistory((items) => [...items.slice(-99), current]);
      setFuture([]);
      return next;
    });
  }

  function setCellValue(value) {
    if (!timerState.running) return;
    if (entryMode === "color") {
      const swatch = colorSwatches[Number(value) - 1];
      if (swatch) {
        setActiveColor(swatch);
        colorSelected(swatch);
      }
      return;
    }
    const editableCells = selectedCells.filter((key) => !givens.has(key));
    if (!editableCells.length) return;
    commitSolveState((current) => {
      const next = {
        digits: { ...current.digits },
        centerNotes: { ...current.centerNotes },
        cornerNotes: { ...current.cornerNotes },
        colors: { ...current.colors },
      };
      for (const key of editableCells) {
        if (entryMode === "center") {
          delete next.digits[key];
          next.centerNotes[key] = toggleListValue(next.centerNotes[key], value);
        } else if (entryMode === "corner") {
          delete next.digits[key];
          next.cornerNotes[key] = toggleListValue(next.cornerNotes[key], value);
        } else {
          next.digits[key] = value;
          delete next.centerNotes[key];
          delete next.cornerNotes[key];
        }
      }
      return next;
    });
  }

  function clearSelected() {
    if (!timerState.running) return;
    if (entryMode === "color") {
      colorSelected("#ffffff");
      return;
    }
    const editableCells = selectedCells.filter((key) => !givens.has(key));
    if (!editableCells.length) return;
    commitSolveState((current) => {
      const next = {
        digits: { ...current.digits },
        centerNotes: { ...current.centerNotes },
        cornerNotes: { ...current.cornerNotes },
        colors: { ...current.colors },
      };
      for (const key of editableCells) {
        delete next.digits[key];
        delete next.centerNotes[key];
        delete next.cornerNotes[key];
      }
      return next;
    });
  }

  function moveSelection(deltaRow, deltaCol) {
    const nextRow = Math.max(0, Math.min(8, selectedRow + deltaRow));
    const nextCol = Math.max(0, Math.min(8, selectedCol + deltaCol));
    setSelectedCells([cellKey(nextRow, nextCol)]);
  }

  function extendKeyboardSelection(deltaRow, deltaCol) {
    const nextRow = Math.max(0, Math.min(8, selectedRow + deltaRow));
    const nextCol = Math.max(0, Math.min(8, selectedCol + deltaCol));
    extendSelectionTo(nextRow, nextCol);
  }

  function extendSelectionTo(row, col) {
    const nextKey = cellKey(row, col);
    setSelectedCells((current) => current.includes(nextKey) ? current : [...current, nextKey]);
  }

  function jumpSelection(row, col, extend = false) {
    if (extend) extendSelectionTo(row, col);
    else setSelectedCells([cellKey(row, col)]);
  }

  function tabSelection(backward = false) {
    const currentIndex = selectedRow * SIZE + selectedCol;
    const nextIndex = (currentIndex + (backward ? SIZE * SIZE - 1 : 1)) % (SIZE * SIZE);
    const nextRow = Math.floor(nextIndex / SIZE);
    const nextCol = nextIndex % SIZE;
    setSelectedCells([cellKey(nextRow, nextCol)]);
  }

  function setRangeSelection(fromKey, toKey) {
    const [startRow, startCol] = coordsFromKey(fromKey);
    const [endRow, endCol] = coordsFromKey(toKey);
    const range = [];
    for (let row = Math.min(startRow, endRow); row <= Math.max(startRow, endRow); row += 1) {
      for (let col = Math.min(startCol, endCol); col <= Math.max(startCol, endCol); col += 1) {
        range.push(cellKey(row, col));
      }
    }
    setSelectedCells(range);
  }

  function beginCellSelection(key, event) {
    event.preventDefault();
    if (!timerState.running) return;
    appShell.current?.focus();
    if (event.shiftKey && selectedCells.length) {
      setRangeSelection(primarySelected, key);
      dragSelection.current = null;
      if (entryMode === "color") {
        const [startRow, startCol] = coordsFromKey(primarySelected);
        const [endRow, endCol] = coordsFromKey(key);
        const range = [];
        for (let row = Math.min(startRow, endRow); row <= Math.max(startRow, endRow); row += 1) {
          for (let col = Math.min(startCol, endCol); col <= Math.max(startCol, endCol); col += 1) {
            range.push(cellKey(row, col));
          }
        }
        colorCells(range, activeColor);
      }
      return;
    }
    if (event.metaKey || event.ctrlKey) {
      dragSelection.current = { mode: "add" };
      setSelectedCells((current) => {
        const next = new Set(current);
        if (next.has(key) && next.size > 1) next.delete(key);
        else next.add(key);
        return [...next];
      });
      if (entryMode === "color") colorCells([key], activeColor);
      return;
    }
    dragSelection.current = { mode: "replace" };
    setSelectedCells([key]);
    if (entryMode === "color") colorCells([key], activeColor);
  }

  function extendCellSelection(key) {
    const drag = dragSelection.current;
    if (!drag) return;
    if (entryMode === "color") colorCells([key], activeColor);
    setSelectedCells((current) => {
      if (current.includes(key)) return current;
      if (drag.mode === "add") return [...current, key];
      return [...current, key];
    });
  }

  function endCellSelection() {
    dragSelection.current = null;
  }

  function handleKeyDown(event) {
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "z") {
      event.preventDefault();
      if (event.shiftKey) redo();
      else undo();
      return;
    }
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "y") {
      event.preventDefault();
      redo();
      return;
    }
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "a") {
      event.preventDefault();
      if (timerState.running) setSelectedCells(CELLS.map(({ row, col }) => cellKey(row, col)));
      return;
    }
    const handled =
      /^[1-9]$/.test(event.key) ||
      ["Backspace", "Delete", "0", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Home", "End", "PageUp", "PageDown", "Tab"].includes(event.key) ||
      ["n", "c", "d", "p"].includes(event.key.toLowerCase());
    if (!handled) return;

    event.preventDefault();
    if (!timerState.running) return;
    if (/^[1-9]$/.test(event.key)) setCellValue(event.key);
    if (event.key === "Backspace" || event.key === "Delete" || event.key === "0") clearSelected();
    if (event.key === "ArrowUp") event.shiftKey ? extendKeyboardSelection(-1, 0) : moveSelection(-1, 0);
    if (event.key === "ArrowDown") event.shiftKey ? extendKeyboardSelection(1, 0) : moveSelection(1, 0);
    if (event.key === "ArrowLeft") event.shiftKey ? extendKeyboardSelection(0, -1) : moveSelection(0, -1);
    if (event.key === "ArrowRight") event.shiftKey ? extendKeyboardSelection(0, 1) : moveSelection(0, 1);
    if (event.key === "Home") jumpSelection(selectedRow, 0, event.shiftKey);
    if (event.key === "End") jumpSelection(selectedRow, 8, event.shiftKey);
    if (event.key === "PageUp") jumpSelection(0, selectedCol, event.shiftKey);
    if (event.key === "PageDown") jumpSelection(8, selectedCol, event.shiftKey);
    if (event.key === "Tab") tabSelection(event.shiftKey);
    if (event.key.toLowerCase() === "d") setEntryMode("digit");
    if (event.key.toLowerCase() === "n") setEntryMode((current) => (current === "center" ? "digit" : "center"));
    if (event.key.toLowerCase() === "c") setEntryMode((current) => (current === "corner" ? "digit" : "corner"));
    if (event.key.toLowerCase() === "p") setEntryMode((current) => (current === "color" ? "digit" : "color"));
  }

  function colorCells(cells, color = activeColor) {
    if (!timerState.running) return;
    commitSolveState((current) => {
      const next = { ...current, colors: { ...current.colors } };
      for (const key of cells) {
        if (color.toLowerCase() === "#ffffff") delete next.colors[key];
        else next.colors[key] = color;
      }
      return next;
    });
  }

  function colorSelected(color = activeColor) {
    colorCells(selectedCells, color);
  }

  function activateColorMode() {
    setEntryMode((current) => current === "color" ? "digit" : "color");
    colorSelected();
  }

  function chooseColor(swatch) {
    setActiveColor(swatch);
    if (entryMode === "color") colorSelected(swatch);
  }

  function undo() {
    setHistory((items) => {
      if (!items.length) return items;
      const previous = items.at(-1);
      setCheckResult(null);
      setFuture((futureItems) => [solveState, ...futureItems]);
      setSolveState(previous);
      return items.slice(0, -1);
    });
  }

  function redo() {
    setFuture((items) => {
      if (!items.length) return items;
      const [next, ...remaining] = items;
      setCheckResult(null);
      setHistory((historyItems) => [...historyItems, solveState]);
      setSolveState(next);
      return remaining;
    });
  }

  function resetSolveState() {
    commitSolveState(() => initialSolveState);
    setSelectedCells(["4,4"]);
    setTimerState({ elapsedMs: 0, running: true, lastStartedAt: Date.now() });
    setNow(Date.now());
  }

  function toggleTimer() {
    setTimerState((current) => {
      const currentNow = Date.now();
      if (current.running) {
        return {
          elapsedMs: current.elapsedMs + Math.max(0, currentNow - current.lastStartedAt),
          running: false,
          lastStartedAt: null,
        };
      }
      return { elapsedMs: current.elapsedMs, running: true, lastStartedAt: currentNow };
    });
    setNow(Date.now());
  }

  async function checkEntries() {
    const snapshot=JSON.stringify(solveState);setChecking(true);setLabCheck("");
    const entries=toCanonicalEntries(solveState),grid=canonical.grid.map((row,r)=>[...row].map((value,c)=>/[1-9]/.test(value)?value:String(entries[`r${r+1}c${c+1}`]||'.')).join(''));
    try{
      const response=await fetch('/api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({puzzle:{...canonical,grid},seconds:5})});
      const result=await response.json();if(!response.ok)throw Error(result.error||'Could not check entries.');
      if(solveSnapshot.current!==snapshot)return;
      const complete=grid.every(row=>/^[1-9]{9}$/.test(row));
      setLabCheck(result.status==='unsatisfiable'?'These entries cannot all be correct: they conflict with the puzzle rules.':result.status==='budget-exhausted'?'The check ran out of time; no conclusion yet.':complete?'Complete: every digit satisfies the puzzle rules.':'These entries still permit a solution. This does not prove each entry is forced.');
    }catch(error){setLabCheck(error.message);}finally{setChecking(false);}
  }
  function checkSolution() {
    const result = { correct: new Set(), incorrect: new Set(), empty: 0, complete: false };
    if (!solution.size) return;
    for (const { row, col } of CELLS) {
      const key = cellKey(row, col);
      const expected = solution.get(key);
      const actual = givens.get(key) || solveState.digits[key];
      if (!actual) {
        result.empty += 1;
      } else if (actual === expected) {
        result.correct.add(key);
      } else {
        result.incorrect.add(key);
      }
    }
    result.complete = result.empty === 0 && result.incorrect.size === 0;
    setCheckResult(result);
  }

  function togglePanel(panel) {
    setOpenPanel((current) => (current === panel ? null : panel));
  }

  function exportSolveState() {
    downloadJson(`${puzzle.id}-solve-state.json`, solveStatePayload());
  }

  function solveStatePayload() {
    return {
      puzzleId: puzzle.id,
      modelKey: semanticKey(canonical),
      exportedAt: new Date().toISOString(),
      solveState,
      timer: {
        elapsedMs,
        running: timerState.running,
      },
    };
  }

  function applySolveStatePayload(payload) {
    if (payload.puzzleId && payload.puzzleId !== puzzle.id) {
      throw new Error(`Solve state is for puzzle ${payload.puzzleId}`);
    }
    if(payload.modelKey && payload.modelKey!==semanticKey(canonical))throw new Error("Solve state belongs to another revision of this puzzle.");
    const imported = payload.solveState || payload;
    commitSolveState(() => normalizeSolveState(imported));
    if (payload.timer && typeof payload.timer.elapsedMs === "number") {
      setTimerState({ elapsedMs: Math.max(0, payload.timer.elapsedMs), running: false, lastStartedAt: null });
      setNow(Date.now());
    }
  }

  function importSolveState(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const payload = JSON.parse(String(reader.result));
        applySolveStatePayload(payload);
      } catch {
        window.alert("That file is not a valid Sudoku Workshop solve-state JSON file.");
      } finally {
        event.target.value = "";
      }
    };
    reader.readAsText(file);
  }

  function generateStateCode() {
    setStateCode(encodeStateCode(solveStatePayload()));
  }

  function generateStateLink() {
    const code = encodeStateCode(solveStatePayload());
    const url = new URL(window.location.href);
    url.searchParams.set("view", "play");
    url.hash = `state=${code}`;
    setStateCode(code);
    setStateLink(url.toString());
  }

  function applyStateCode() {
    try {
      applySolveStatePayload(decodeStateCode(stateCode));
    } catch {
      window.alert("That is not a valid Sudoku Workshop solve-state code.");
    }
  }

  return (
    <main className={"app-shell"+(readOnly?" recording-preview":"")} onKeyDown={readOnly?undefined:handleKeyDown} tabIndex={0} ref={appShell}>
      <section className="top-bar">
        <div className="brand-strip">
          <button type="button" className="menu-button" aria-label="Open design studio" onClick={onDesign}>
            <Menu size={25} />
          </button>
          <h1>{puzzle.title}</h1>
          <button className="studio-link" onClick={onDesign}>Design studio</button>
        </div>
        <div className="top-actions">
          <div className="timer-pill" aria-label={`Timer ${formatElapsed(elapsedMs)}`}>
            <Clock3 size={17} />
            <span>{formatElapsed(elapsedMs)}</span>
            <button type="button" onClick={toggleTimer} aria-label="Toggle timer">
              {timerState.running ? <Pause size={15} /> : <Play size={15} />}
            </button>
          </div>
          <div className="meta-pills">
            {puzzle.tags?.map((tag) => <span key={tag}>{tag}</span>)}
          </div>
        </div>
      </section>
      <div className="entry-mode-indicator" role="status" aria-label="Current entry mode">
        {readOnly ? 'AGENT RECORDING · YOUR MARKS ARE PRESERVED' : entryModeLabels[entryMode]}
      </div>

      <section className="play-area">
        <div className="board-wrap" style={{ "--digit-size": `${designFor(puzzle).digitSize / 9}cqw`, "--digit-weight": designFor(puzzle).digitWeight, "--digit-color": designFor(puzzle).ink, fontFamily: designFor(puzzle).fontFamily, background: designFor(puzzle).paper, margin: `calc(var(--board-size) * ${proofPadding(puzzle, designFor(puzzle)) / 900})` }}>
          {readOnly && <svg className="coordinate-layer" viewBox="-35 -35 970 970" aria-hidden="true">{Array.from({length:9},(_,i)=><g key={i}><text x={50+i*100} y="-12" textAnchor="middle">{i+1}</text><text x="-18" y={57+i*100} textAnchor="middle">{i+1}</text></g>)}</svg>}
          <svg className="variant-layer variant-cell-background" viewBox="0 0 900 900" aria-hidden="true"><CellBackgrounds colors={puzzle.cellColors}/></svg>
          <svg className="variant-layer variant-underlay" viewBox="0 0 900 900" aria-hidden="true"><ArtworkLayer puzzle={puzzle} layer="underlay" /></svg>
          <svg className="variant-layer grid-layer" viewBox="0 0 900 900" aria-hidden="true"><GridLines design={designFor(puzzle)} /></svg>
          <svg className="variant-layer variant-overlay" viewBox="0 0 900 900" aria-hidden="true"><ArtworkLayer puzzle={puzzle} layer="overlay" /></svg>
          <div className="sudoku-board" role="grid" aria-label={puzzle.title} onPointerLeave={endCellSelection} onPointerUp={endCellSelection} onPointerCancel={endCellSelection}>
            {CELLS.map(({ row, col }) => {
              const key = cellKey(row, col);
              const given = givens.get(key);
              const value = given || solveState.digits[key];
              const isSelected = selectedSet.has(key);
              const sameDigit = !readOnly && selectedValue && value === selectedValue;
              return (
                <button
                  key={key}
                  className={[
                    "cell",
                    given ? "given" : "",
                    isSelected ? "selected" : "",
                    settings.showPeerHighlights && peers.has(key) ? "peer" : "",
                    sameDigit ? "same-digit" : "",
                    conflicts.has(key) ? "conflict" : "",
                    checkResult?.correct.has(key) && !given ? "solution-correct" : "",
                    checkResult?.incorrect.has(key) ? "solution-incorrect" : "",
                  ].join(" ")}
                  style={{ backgroundColor: solveState.colors[key] || undefined }}
                  onPointerDown={(event) => beginCellSelection(key, event)}
                  onPointerEnter={() => extendCellSelection(key)}
                  onPointerUp={endCellSelection}
                  role="gridcell"
                  aria-label={`r${row + 1}c${col + 1}`}
                >
                  {value ? <span className="digit">{value}</span> : <Notes center={solveState.centerNotes[key]} corner={solveState.cornerNotes[key]} />}
                </button>
              );
            })}
          </div>
          <svg className="variant-layer variant-foreground" viewBox="0 0 900 900" aria-hidden="true"><ArtworkLayer puzzle={puzzle} layer="foreground" /></svg>
          <SelectionOverlay cells={selectedCells} />
          <FogOverlay hiddenCells={hiddenFogCells} fog={puzzle.fog} />
          {!timerState.running && !readOnly ? (
            <div className="pause-overlay" role="status" aria-live="polite">
              <Clock3 size={24} />
              <span>Paused</span>
            </div>
          ) : null}
        </div>

        <aside className="control-panel">
          <div className="icon-toolbar" aria-label="Puzzle tools">
            <button type="button" className={openPanel === "settings" ? "active-tool" : ""} title="Settings" aria-label="Settings" aria-expanded={openPanel === "settings"} onClick={() => togglePanel("settings")}><Settings size={34} /></button>
            <button type="button" title="Focus board" aria-label="Focus board" onClick={() => appShell.current?.focus()}><Maximize2 size={31} /></button>
            <button type="button" className={openPanel === "rules" ? "active-tool" : ""} title="Rules" aria-label="Rules" aria-expanded={openPanel === "rules"} onClick={() => togglePanel("rules")}><HelpCircle size={34} /></button>
            <button type="button" title={timerState.running ? "Pause timer" : "Resume timer"} aria-label={timerState.running ? "Pause timer" : "Resume timer"} onClick={toggleTimer}>
              {timerState.running ? <Pause size={32} /> : <Play size={32} />}
            </button>
            <button type="button" title="Reset solving marks" aria-label="Reset solving marks" onClick={resetSolveState}><RotateCcw size={34} /></button>
          </div>

          <div className="number-panel">
            <div className="number-grid">
              {Array.from({ length: 9 }, (_, index) => String(index + 1)).map((digit, index) => {
                const count = digitCounts[digit] || 0;
                const complete = count >= 9;
                const colorShortcut = colorSwatches[index];
                return (
                  <button
                    key={digit}
                    className={[
                      selectedValue === digit ? "active-digit" : "",
                      complete ? "complete-digit" : "",
                      entryMode === "color" ? "color-digit" : "",
                    ].join(" ")}
                    onClick={() => setCellValue(digit)}
                    aria-label={entryMode === "color" && colorShortcut ? `Apply color ${digit}` : `Enter ${digit}, ${count} of 9 placed`}
                  >
                    {entryMode === "color" && colorShortcut ? (
                      <span className="number-swatch" style={{ background: colorShortcut }} />
                    ) : (
                      <>
                        <span className="number-value">{digit}</span>
                        <span className="number-count">{count}/9</span>
                      </>
                    )}
                  </button>
                );
              })}
              <button className="zero-button" onClick={clearSelected} aria-label={entryMode === "color" ? "Clear selected colors" : "Clear selected cells"}>
                <span className="number-value">0</span>
              </button>
              <button className="clear-button" onClick={clearSelected} aria-label={entryMode === "color" ? "Clear selected colors" : "Clear selected cells"}>
                <Eraser size={42} />
              </button>
            </div>
          </div>

          <div className="mode-panel" aria-label="Entry mode">
            <button className={entryMode === "digit" ? "active" : ""} onClick={() => setEntryMode("digit")} aria-label="Digit mode" aria-pressed={entryMode === "digit"}>
              <span className="mode-icon">9</span>
            </button>
            <button className={entryMode === "center" ? "active" : ""} onClick={() => setEntryMode("center")} aria-label="Center notes" aria-pressed={entryMode === "center"}>
              <NoteModeIcon kind="center" />
            </button>
            <button className={entryMode === "corner" ? "active" : ""} onClick={() => setEntryMode("corner")} aria-label="Corner notes" aria-pressed={entryMode === "corner"}>
              <NoteModeIcon kind="corner" />
            </button>
            <button className={["paint-button", entryMode === "color" ? "active" : ""].join(" ")} onClick={activateColorMode} aria-label="Color mode" aria-pressed={entryMode === "color"}>
              <Palette size={32} />
            </button>
          </div>

          <div className="bottom-toolbar">
            <button onClick={undo} disabled={!history.length} aria-label="Undo"><Undo2 size={40} /></button>
            <button onClick={redo} disabled={!future.length} aria-label="Redo"><Redo2 size={40} /></button>
            <button onClick={checkEntries} disabled={checking} aria-label="Check entries"><CheckCircle2 size={40} /></button>
            <button type="button" onClick={() => downloadJson(`${puzzle.id}.json`, canonical)} aria-label="Download puzzle JSON"><FileDown size={38} /></button>
          </div>

          <div className="swatches" aria-label="Cell colors">
            {colorSwatches.map((swatch) => (
              <button
                key={swatch}
                className={swatch === activeColor ? "selected-swatch" : ""}
                style={{ background: swatch }}
                onClick={() => chooseColor(swatch)}
                title={swatch}
              />
            ))}
          </div>

          {labCheck&&<p className="check-summary" role="status">{labCheck}</p>}
          {checking&&<p className="check-summary" role="status">Checking your entries…</p>}
          {checkResult ? (
            <p className={checkResult.complete ? "check-summary solved" : "check-summary"}>
              {checkResult.complete ? "Solved" : `${checkResult.incorrect.size} wrong, ${checkResult.empty} empty`}
            </p>
          ) : null}

          <section className={["utility-panel", openPanel === "rules" ? "open" : ""].join(" ")} aria-hidden={openPanel !== "rules"} aria-label="Puzzle rules">
            <h2>Rules</h2>
            <div className="rules-list">
              {rules.map((rule, index) => <p key={`${index}-${rule}`}>{rule}</p>)}
            </div>
          </section>

          <section className={["utility-panel", openPanel === "settings" ? "open" : ""].join(" ")} aria-hidden={openPanel !== "settings"} aria-label="Puzzle settings">
            <h2>Tools</h2>
            <p className="solver-hint">Drag to select. Ctrl/Cmd-drag adds cells. Shift-click selects a rectangle. D/N/C switch entry modes.</p>
            <label className="setting-toggle">
              <input
                type="checkbox"
                checked={settings.showPeerHighlights}
                onChange={(event) => setSettings((current) => ({ ...current, showPeerHighlights: event.target.checked }))}
              />
              <span>Highlight row, column, and box</span>
            </label>
            <div className="state-code-tools">
              <label htmlFor="solve-state-code">Solve-state code</label>
              <textarea id="solve-state-code" value={stateCode} onChange={(event) => setStateCode(event.target.value)} rows={3} spellCheck="false" />
              <div className="state-code-actions">
                <button className="wide-button" type="button" onClick={generateStateCode}>Generate code</button>
                <button className="wide-button" type="button" onClick={applyStateCode}>Apply code</button>
              </div>
              <button className="wide-button" type="button" onClick={generateStateLink}>Generate link</button>
              <input className="state-link-output" value={stateLink} readOnly aria-label="Solve-state link" />
            </div>
            <div className="file-actions">
              <button className="wide-button" onClick={exportSolveState}>
                <Save size={17} /> Export
              </button>
              <label className="wide-button import-button">
                <FileUp size={17} /> Import
                <input type="file" accept="application/json,.json" onChange={importSolveState} />
              </label>
              <button type="button" className="wide-button" onClick={() => downloadJson(`${puzzle.id}.json`, canonical)}>
                <FileDown size={17} /> Download puzzle JSON
              </button>
            </div>
          </section>

          <p className="creator-credit">Created by <span>{puzzle.author || "Unknown"}</span></p>
        </aside>
      </section>
    </main>
  );
}

function findConflicts(givens, digits) {
  const values = new Map([...givens.entries(), ...Object.entries(digits)]);
  const conflicts = new Set();
  for (const [key, value] of values.entries()) {
    const [row, col] = coordsFromKey(key);
    for (const peer of peersOf(row, col)) {
      if (values.get(peer) === value) {
        conflicts.add(key);
        conflicts.add(peer);
      }
    }
  }
  return conflicts;
}

function countDigits(givens, digits) {
  const counts = Object.fromEntries(Array.from({ length: 9 }, (_, index) => [String(index + 1), 0]));
  for (const value of [...givens.values(), ...Object.values(digits)]) {
    if (counts[value] !== undefined) counts[value] += 1;
  }
  return counts;
}

function hiddenFogCellKeys(fogItems = [], givens, solution, digits) {
  const fogCells = new Set();
  const revealed = new Set();
  const correctOrGiven = new Set(givens.keys());
  if (solution.size) {
    for (const [key, value] of Object.entries(digits)) {
      if (solution.get(key) === value) correctOrGiven.add(key);
    }
  }

  for (const fog of fogItems || []) {
    const cells = fog.cells?.map(normalizeCellRef).filter(Boolean) || [];
    const localFogCells = new Set(cells);
    for (const key of cells) fogCells.add(key);
    const radius = fog.revealRadius ?? 1;
    for (const seed of correctOrGiven) {
      const [seedRow, seedCol] = coordsFromKey(seed);
      for (const key of cells) {
        const [row, col] = coordsFromKey(key);
        if (Math.max(Math.abs(row - seedRow), Math.abs(col - seedCol)) <= radius) {
          revealed.add(key);
        }
      }
      if (localFogCells.has(seed)) revealed.add(seed);
    }
  }

  return [...fogCells].filter((key) => !revealed.has(key));
}

function normalizeRules(rules) {
  if (Array.isArray(rules)) return rules.filter(Boolean).map(String);
  return [String(rules || "")].filter(Boolean);
}

function formatElapsed(milliseconds) {
  const totalSeconds = Math.floor(milliseconds / 1000);
  const hours = Math.floor(totalSeconds / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const seconds = totalSeconds % 60;
  if (hours) return `${hours}:${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
  return `${minutes}:${String(seconds).padStart(2, "0")}`;
}

function Notes({ center = [], corner = [] }) {
  return (
    <>
      <span className="corner-notes">{Array.from({ length: 9 }, (_, i) => <i key={i}>{corner.includes(String(i + 1)) ? i + 1 : ""}</i>)}</span>
      <span className="center-notes">{center.join("")}</span>
    </>
  );
}

function NoteModeIcon({ kind }) {
  if (kind === "corner") {
    return (
      <span className="mode-icon note-mode-icon corner-mode-icon" aria-hidden="true">
        <i>1</i><i>3</i><i>7</i><i>9</i>
      </span>
    );
  }
  return <span className="mode-icon note-mode-icon center-mode-icon" aria-hidden="true">123</span>;
}

function SelectionOverlay({ cells }) {
  const paths = boundaryPaths(cells, 5);
  return (
    <svg className="selection-layer" viewBox="0 0 900 900" aria-hidden="true">
      <g className="selection-fill">
        {cells.map((key) => {
          const [row, col] = coordsFromKey(key);
          return <rect key={key} x={col * 100} y={row * 100} width="100" height="100" />;
        })}
      </g>
      <g className="selection-outline" fill="none" strokeLinecap="round" strokeLinejoin="round">
        {paths.map((path, index) => <path key={index} d={path} strokeWidth="8" />)}
      </g>
    </svg>
  );
}

createRoot(document.getElementById("root")).render(<App />);
