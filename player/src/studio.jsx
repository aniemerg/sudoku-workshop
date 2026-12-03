import React, { useEffect, useMemo, useRef, useState } from "react";
import Ajv2020 from "ajv/dist/2020";
import { ArrowDownToLine, ArrowUpFromLine, BookOpen, ChevronRight, FileCode2, Grid2X2, Play, Printer, RotateCcw, Search, SlidersHorizontal } from "lucide-react";
import schema from "../schemas/puzzle.schema.json";
import { PuzzleSvg } from "./puzzle-art.jsx";
import { designFor } from "./geometry.mjs";
import "./studio.css";
import { AppearancePanel } from "./appearance-panel.jsx";
import { CellColorsPanel } from "./cell-colors-panel.jsx";
import { validateGeometry } from "./validate-geometry.mjs";

const library = []; // The parent lab owns the collection.
const validate = new Ajv2020({ allErrors: true, strict: false }).compile(schema);
const groups = ["lines","cages","arrows","thermos","dots","markers","regions","borders","bars","quadruples","inequalities","clues","diagonals","overlays","graphics","fog"];
const storageKey = id => `sudoku-workshop:draft:${id}`;
function restored(puzzle) { try { const saved=JSON.parse(localStorage.getItem(storageKey(puzzle.id))); return saved && validate(saved) ? saved : puzzle; } catch { return puzzle; } }
function download(name, content, type) {
  const url=URL.createObjectURL(new Blob([content],{type})), a=document.createElement("a"); a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function validatePuzzle(value) {
  if (!validate(value)) throw new Error(validate.errors.slice(0,5).map(e=>`${e.instancePath || "Puzzle"} ${e.message}`).join("\n"));
  const errors=validateGeometry(value);
  if (errors.length) throw new Error(errors.join("\n"));
  return value;
}

export function DesignStudio({ initialPuzzle, onPlay, labMode=false, embedded=false, onAppearanceChange }) {
  const choices=useMemo(()=>[...new Map([initialPuzzle,...library].map(p=>[p.id,p])).values()].sort((a,b)=>(a.specimen?0:a.reference?1:2)-(b.specimen?0:b.reference?1:2)||a.title.localeCompare(b.title)),[initialPuzzle]);
  const initial=initialPuzzle.id === "demo-renban-killer" ? library.find(p=>p.id === "line-and-form") || initialPuzzle : initialPuzzle;
  const [puzzle,setPuzzle]=useState(()=>labMode?initial:restored(initial));
  const [search,setSearch]=useState("");
  const [tab,setTab]=useState("color");
  const [view,setView]=useState("puzzle");
  const [draft,setDraft]=useState(()=>JSON.stringify(puzzle,null,2));
  const [error,setError]=useState("");
  const [notice,setNotice]=useState("");
  const [reference,setReference]=useState(null);
  const [compare,setCompare]=useState("overlay");
  const [opacity,setOpacity]=useState(0.5);
  const [imageScale,setImageScale]=useState(100);
  const [imageX,setImageX]=useState(0), [imageY,setImageY]=useState(0);
  const [paper,setPaper]=useState("a4");
  const [gridMM,setGridMM]=useState(140);
  const [showSolution,setShowSolution]=useState(false);
  const [selectedCells,setSelectedCells]=useState([]);
  const [fillSelectionMode,setFillSelectionMode]=useState("cages");
  const selectionGesture=useRef({active:false,adding:true});
  const svgRef=useRef(null), importRef=useRef(null), referenceRef=useRef(null);
  const design=designFor(puzzle);
  const filtered=choices.filter(p=>`${p.title} ${p.author || ""} ${(p.tags || []).join(" ")}`.toLowerCase().includes(search.toLowerCase()));
  const rules=Array.isArray(puzzle.rules)?puzzle.rules:[puzzle.rules];
  const count=groups.reduce((n,key)=>n+(puzzle[key]?.length || 0),0);
  useEffect(()=>{setDraft(JSON.stringify(puzzle,null,2));try{localStorage.setItem(storageKey(puzzle.id),JSON.stringify(puzzle));setNotice("Saved in this browser");}catch{setNotice("Download JSON to keep your changes");}},[puzzle]);
  useEffect(()=>()=>{if(reference)URL.revokeObjectURL(reference);},[reference]);
  useEffect(()=>{if(labMode)setPuzzle(initialPuzzle);},[initialPuzzle,labMode]);
  useEffect(()=>{setSelectedCells([]);setFillSelectionMode("cages");selectionGesture.current.active=false;},[puzzle.id]);
  function applyAppearance(next){setPuzzle(onAppearanceChange?onAppearanceChange(next):next);}
  function selectionCells(cells) {
    if(fillSelectionMode==="cells")return [...new Set(cells)];
    // Expand overlapping cages together so a whole-cage gesture cannot leave
    // another touched cage only partly selected.
    const pending=new Set(cells), result=new Set();
    let changed=true;
    while(changed){
      changed=false;
      for(const cage of puzzle.cages || [])if(cage.cells.some(cell=>pending.has(cell)))
        for(const cell of cage.cells){result.add(cell);if(!pending.has(cell)){pending.add(cell);changed=true;}}
    }
    return [...result];
  }
  function selectCells(cells){setSelectedCells(selectionCells(cells));}
  function changeFillSelectionMode(mode){setFillSelectionMode(mode);setSelectedCells([]);selectionGesture.current.active=false;}
  function selectCell(cell,event) {
    event.preventDefault();
    const group=selectionCells([cell]);
    selectionGesture.current={active:group.length>0,adding:!group.every(c=>selectedCells.includes(c))};
    if(!group.length)return;
    const adding=selectionGesture.current.adding;
    setSelectedCells(cells=>adding?[...new Set([...cells,...group])]:cells.filter(c=>!group.includes(c)));
  }
  function dragCell(cell,event) {
    if(event.buttons!==1||!selectionGesture.current.active)return;
    const group=selectionCells([cell]);
    if(!group.length)return;
    const adding=selectionGesture.current.adding;
    setSelectedCells(cells=>adding?[...new Set([...cells,...group])]:cells.filter(c=>!group.includes(c)));
  }
  const changeDesign=(key,value)=>setPuzzle(p=>({...p,design:{...p.design,[key]:value}}));
  function select(next) {setPuzzle(restored(next));setError("");setShowSolution(false);}
  function applyJSON(text) {try{const next=validatePuzzle(JSON.parse(text));setPuzzle(next);setError("");setNotice("Puzzle applied");}catch(e){setError(e.message);}}
  function exportSVG() {
    const svg=svgRef.current.cloneNode(true);svg.removeAttribute("class");svg.removeAttribute("style");
    svg.querySelectorAll('[data-editor-selection]').forEach(node=>node.remove());
    const size=svg.viewBox.baseVal.width;svg.setAttribute("width",String(size));svg.setAttribute("height",String(size));
    download(`${puzzle.id}${showSolution?"-solution":""}.svg`,`<?xml version="1.0" encoding="UTF-8"?>\n${new XMLSerializer().serializeToString(svg)}`,"image/svg+xml");
    setNotice("Vector artwork exported");
  }
  function printProof(){ setView("page");requestAnimationFrame(()=>requestAnimationFrame(()=>window.print())); }
  const paperSize=paper === "letter" ? "215.9mm 279.4mm" : "210mm 297mm";
  return <main className={`studio-shell ${embedded?"studio-embedded":""}`}>
    <style>{`@page { size: ${paperSize}; margin: 0; }`}</style>
    <header className="studio-header">
      <a className="press-brand" href={labMode?"/player/?id="+encodeURIComponent(puzzle.id)+"&view=studio"+(embedded?"&embed=1":""):location.pathname+location.search}><span className="press-symbol"><Grid2X2 size={22}/></span>Sudoku Workshop</a>
      <span className="header-divider"/><span className="studio-location">Puzzle studio · colors and print proofs</span>
      <div className="studio-actions">
        <button onClick={()=>onPlay(puzzle)}><Play size={15}/>Play</button>
        <button onClick={exportSVG}><ArrowDownToLine size={16}/>Export SVG</button>
        <button className="primary-button" onClick={printProof}><Printer size={16}/>Print proof</button>
      </div>
    </header>
    <div className="studio-workspace">
      <aside className="library-panel">
        <div className="panel-heading"><span>COLLECTION</span><span>{choices.length.toString().padStart(2,"0")}</span></div>
        <label className="puzzle-search"><Search size={15}/><input aria-label="Search puzzles" placeholder="Find a puzzle or variant" value={search} onChange={e=>setSearch(e.target.value)}/></label>
        <div className="library-list" aria-label="Puzzle collection">
          {filtered.map(p=><button className={`library-item ${p.id===puzzle.id?"is-selected":""}`} key={p.id} onClick={()=>select(p)}><span>{p.title}</span><small>{p.author || "Author not listed"}</small>{p.id===puzzle.id&&<ChevronRight size={15}/>}</button>)}
          {!filtered.length&&<p className="quiet-message">No matching puzzles.</p>}
        </div>
        {!labMode&&<div className="library-bottom"><button onClick={()=>importRef.current.click()}><ArrowUpFromLine size={15}/>Import puzzle JSON</button><input ref={importRef} hidden type="file" accept=".json,application/json" onChange={async e=>{const f=e.target.files?.[0];if(f)applyJSON(await f.text());e.target.value="";}}/><p>Your changes stay in this browser.<br/>Export JSON to keep a source file.</p></div>}
      </aside>
      <section className="proof-workspace" aria-label="Puzzle proof">
        <div className="proof-heading"><div><p className="eyebrow">PUZZLE STUDIES <span>/</span> 01</p><h1>{puzzle.title}</h1><p className="proof-byline">{puzzle.author || "Untitled author"}{puzzle.specimen ? " · Design specimen" : ""}</p></div><span className="vector-badge">SVG · 9 × 9</span></div>
        <div className="proof-toolbar"><div className="segmented" aria-label="Preview mode"><button aria-pressed={view==="puzzle"} onClick={()=>setView("puzzle")}><Grid2X2 size={14}/>Puzzle</button><button aria-pressed={view==="page"} onClick={()=>setView("page")}><BookOpen size={14}/>Page proof</button></div><span>{count} marks <span className="toolbar-dot">·</span> Vector artwork</span></div>
        <div className={`proof-stage ${view === "page" ? "page-stage":""} ${reference && compare === "side" && view === "puzzle"?"side-compare":""}`}>
          <article className={`proof-sheet ${view === "page"?`page-sheet ${paper}`:""}`} style={{"--grid-mm":`${gridMM}mm`}}>
            {view === "page"&&<div className="page-heading"><p>SUDOKU WORKSHOP <span>PRINT STUDY</span></p><h2>{puzzle.title}</h2><small>{puzzle.author}</small></div>}
            <div className="proof-artwork">
              <PuzzleSvg puzzle={puzzle} design={design} svgRef={svgRef} showSolution={showSolution} selectedCells={selectedCells} onCellPointerDown={tab==='cells'&&view==='puzzle'?selectCell:undefined} onCellPointerEnter={dragCell}/>
              {reference && view === "puzzle" && compare !== "side"&&<img className="reference-overlay" alt="Uploaded visual reference" src={reference} style={{opacity,transform:`translate(${imageX}%,${imageY}%) scale(${imageScale/100})`,mixBlendMode:compare === "difference" ? "difference":"normal"}}/>}
            </div>
            {view === "page"&&<><div className="page-rules">{rules.map((rule,i)=><p key={i}>{rule}</p>)}</div><footer className="page-footer"><span>{showSolution?"SOLUTION":puzzle.specimen?"DESIGN SPECIMEN":"SUDOKU"}</span><span>01</span></footer></>}
          </article>
          {reference && compare === "side" && view === "puzzle"&&<div className="reference-sheet"><img alt="Uploaded visual reference" src={reference}/><span>Reference</span></div>}
        </div>
        <div className="proof-caption"><span>{view === "page"?`${paper === "a4"?"A4":"US Letter"} · ${gridMM} mm artwork` : "One coordinate system, from screen to paper."}</span><span role="status">{notice}</span></div>
        {view === "puzzle"&&<section className="studio-rules"><p className="eyebrow">{puzzle.specimen?"ABOUT THIS SPECIMEN":"THE RULES"}</p>{rules.map((rule,i)=><p key={i}>{rule}</p>)}{puzzle.source?.url&&/^https?:\/\//.test(puzzle.source.url)&&<a href={puzzle.source.url} target="_blank" rel="noreferrer">Original puzzle by {puzzle.author} ↗</a>}</section>}
      </section>
      <aside className="inspector-panel">
        <div className="inspector-tabs" aria-label="Inspector"><button aria-pressed={tab==="color"} onClick={()=>setTab("color")}>Clue colors</button><button aria-pressed={tab==="cells"} onClick={()=>{setTab("cells");setView("puzzle");}}>Cage fills</button><button aria-pressed={tab==="design"} onClick={()=>setTab("design")}><SlidersHorizontal size={14}/>Design</button>{!labMode&&<button aria-pressed={tab==="source"} onClick={()=>setTab("source")}><FileCode2 size={14}/>Source</button>}</div>
        {error&&<p className="studio-error" role="alert">{error}</p>}
        {tab === "cells" ? <CellColorsPanel key={puzzle.id} puzzle={puzzle} selected={selectedCells} setSelected={selectCells} mode={fillSelectionMode} setMode={changeFillSelectionMode} onChange={applyAppearance}/> : tab === "color" ? <AppearancePanel key={puzzle.id} puzzle={puzzle} onChange={applyAppearance} supportedOnly={labMode}/> : tab === "design"?<>
          <section className="inspector-section"><h2>Grid & typography</h2><p>Fine adjustments in board units.<br/>One cell is 100 units.</p>
            {[['gridWidth','Cell rules',0.5,4,0.1],['boxWidth','Box rules',2,10,0.1],['outerWidth','Outer frame',2,12,0.1],['digitSize','Digit size',40,80,1],['padding','Artboard margin',0,140,0.25]].map(([key,label,min,max,step])=><label className="range-control" key={key}><span>{label}<output>{Number(design[key]).toFixed(step===0.25?2:step<1?1:0)}</output></span><input aria-label={label} type="range" min={min} max={max} step={step} value={design[key]} onChange={e=>changeDesign(key,Number(e.target.value))}/></label>)}
            <label className="select-control">Numerals<select aria-label="Numeral font" value={design.fontFamily} onChange={e=>changeDesign("fontFamily",e.target.value)}><option value="Arial, Helvetica, sans-serif">Arial / Helvetica</option><option value="Georgia, serif">Georgia</option><option value="Verdana, sans-serif">Verdana</option><option value="'Courier New', monospace">Courier</option>{!["Arial, Helvetica, sans-serif","Georgia, serif","Verdana, sans-serif","'Courier New', monospace"].includes(design.fontFamily)&&<option>{design.fontFamily}</option>}</select></label>
            <div className="color-controls"><label><input aria-label="Ink color" type="color" value={design.ink} onChange={e=>changeDesign("ink",e.target.value)}/>Ink</label><label><input aria-label="Paper color" type="color" value={design.paper} onChange={e=>changeDesign("paper",e.target.value)}/>Paper</label></div>
          </section>
          <section className="inspector-section"><h2>Marks on this board <span>{count}</span></h2><div className="mark-inventory">{groups.filter(g=>puzzle[g]?.length).map(g=><div key={g}><span>{g}</span><b>{puzzle[g].length}</b></div>)}</div><p>Every mark can be adjusted in Source, including color, weight and position.</p></section>
          <section className="inspector-section"><h2>Compare a reference</h2><p>Load a puzzle image to check alignment and detail. It stays on your device.</p><button className="full-button" onClick={()=>referenceRef.current.click()}><ArrowUpFromLine size={14}/>{reference?"Replace image":"Choose reference image"}</button><input hidden ref={referenceRef} type="file" accept="image/png,image/jpeg,image/webp" onChange={e=>{const f=e.target.files?.[0];if(f){setReference(URL.createObjectURL(f));setView("puzzle");}e.target.value="";}}/>
            {reference&&<><label className="select-control">Comparison<select aria-label="Comparison mode" value={compare} onChange={e=>{setCompare(e.target.value);if(e.target.value==="difference")setOpacity(1);}}><option value="overlay">Overlay</option><option value="difference">Difference</option><option value="side">Side by side</option></select></label>{compare!=="side"&&[["Reference opacity",opacity,setOpacity,0,1,0.01],["Reference scale",imageScale,setImageScale,80,120,0.1],["Reference horizontal offset",imageX,setImageX,-15,15,0.1],["Reference vertical offset",imageY,setImageY,-15,15,0.1]].map(([label,value,set,min,max,step])=><label className="range-control" key={label}><span>{label}<output>{value}</output></span><input aria-label={label} type="range" min={min} max={max} step={step} value={value} onChange={e=>set(Number(e.target.value))}/></label>)}<button className="text-button" onClick={()=>setReference(null)}>Remove reference</button></>}
          </section>
          <section className="inspector-section"><h2>Page proof</h2><label className="select-control">Paper<select aria-label="Paper size" value={paper} onChange={e=>setPaper(e.target.value)}><option value="a4">A4</option><option value="letter">US Letter</option></select></label><label className="range-control"><span>Artwork width<output>{gridMM} mm</output></span><input aria-label="Artwork width" type="range" min="90" max="160" value={gridMM} onChange={e=>setGridMM(Number(e.target.value))}/></label>{puzzle.solution&&<label className="solution-toggle"><input type="checkbox" checked={showSolution} onChange={e=>setShowSolution(e.target.checked)}/>Show supplied solution</label>}<p>A single-page layout study. Book typography and spreads come after the puzzle proofs.</p></section>
        </>:<section className="source-editor"><h2>Puzzle source</h2><p>Edit the JSON, then apply to redraw. Export includes your design settings.</p><textarea aria-label="Puzzle JSON source" spellCheck="false" value={draft} onChange={e=>setDraft(e.target.value)}/><button className="primary-button full-button" onClick={()=>applyJSON(draft)}>Apply changes</button><p>Use <code>graphics</code> for free paths, curves, ellipses and text. Use <code>points</code> for lines that leave cell centers.</p></section>}
        <div className="inspector-footer">{labMode?<p>Color and fill changes here are a preview in this browser and are not written to the design file. To keep one, set the same colors in the design file's appearance block. Grid typography, reference overlays and print settings are local proof previews.</p>:<><button className="full-button mobile-import" onClick={()=>importRef.current.click()}><ArrowUpFromLine size={14}/>Import puzzle JSON</button><button className="full-button" onClick={()=>download(`${puzzle.id}.json`,JSON.stringify(puzzle,null,2),"application/json")}><ArrowDownToLine size={14}/>Export puzzle JSON</button><button className="text-button" onClick={()=>{const original=choices.find(p=>p.id===puzzle.id);if(original)setPuzzle(original);else setPuzzle(p=>({...p,design:undefined}));setError("");}}><RotateCcw size={12}/>Reset to source</button></>}</div>
      </aside>
    </div>
  </main>;
}
