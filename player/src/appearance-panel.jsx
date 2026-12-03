import React, { useState } from "react";
import { DEFAULT_ORDER, defaultLayer } from "./puzzle-art.jsx";
import { PALETTES } from "./paint.jsx";
import { isXvMarker } from "../../web/variant-art.js";

const families = ["lines", "cages", "thermos", "arrows", "dots", "markers", "regions", "overlays", "diagonals", "graphics", "borders", "bars", "quadruples", "inequalities", "clues"];
const defaults = { lines:"#8f61d4", thermos:"#9ca3af", arrows:"#a1a1a1", cages:"#e9c4d2", regions:"#d9e2ad" };
export function AppearancePanel({ puzzle, onChange, supportedOnly=false }) {
  const editable = (key,item) => !(supportedOnly && key==="dots") && !(key==="markers" && isXvMarker(item));
  const available = families.filter(key=>puzzle[key]?.some(item=>editable(key,item)));
  const [chosen,setChosen] = useState(available[0] || "lines"), [scope,setScope] = useState("all"), [previous,setPrevious] = useState(null);
  const family = available.includes(chosen) ? chosen : available[0], items=(puzzle[family] || []).filter(item=>editable(family,item));
  const selected = scope === "all" ? items : items.filter(item=>item.id === scope);
  const first = selected[0];
  const fillFamily = ["overlays","graphics","dots",...(supportedOnly?[]:["cages"])].includes(family);
  const colorKey = fillFamily ? "fill" : "color";
  const paintKey = family === "cages" ? "fillPaint" : "paint";
  const patterned = ["lines","thermos","arrows","cages"].includes(family);
  const paint = first?.[paintKey], mode=paint?.type || "solid";
  const colors=paint?.colors || PALETTES.woodland.colors;
  const lineDefaults={renban:"#8f61d4",whisper:"#4d9a62",germanWhisper:"#4d9a62",palindrome:"#9ca3af",regionSum:"#5aa6a6",between:"#d1a741",lockout:"#d946ef"};
  const color=first?.[colorKey] || (family === "dots" ? first?.color || (first?.kind === "white"?"#ffffff":"#111111") : family === "lines" ? lineDefaults[first?.type] : null) || defaults[family] || (fillFamily?"none":"#222222");
  const baseOpacity={cages:0.18,lines:0.86,thermos:0.74,regions:0.34,diagonals:0.46}[family] ?? 1;
  const opacityKey=family === "cages" ? "fillOpacity" : "opacity";
  function change(fn) {
    setPrevious(puzzle);
    onChange({...puzzle,[family]:(puzzle[family] || []).map(item=>editable(family,item) && (scope === "all" || item.id === scope) ? fn(item,items.indexOf(item)) : item)});
  }
  const patch = value => change(item=>({...item,...value}));
  const changePaint = fields => change(item=>({...item,[paintKey]:{type:mode === "solid" ? "camouflage" : mode,colors,...item[paintKey],...fields}}));
  function solidItem(item,value) {
    const next={...item,[colorKey]:value};delete next[paintKey];
    if(family === "cages" && item.labelBackground === item.fill) next.labelBackground=value;
    return next;
  }
  const solid = value => change(item=>solidItem(item,value));
  function palette(key) {
    const values=PALETTES[key].colors, types=[...new Set(items.map(item=>item.type || "line"))];
    change((item,i)=>mode === "solid" ? solidItem(item,values[(family === "lines" ? types.indexOf(item.type || "line") : i)%values.length]) : {...item,[paintKey]:{...item[paintKey],type:mode,colors:values}});
  }
  if(!available.length) return <section className="inspector-section"><h2>Color & layers</h2><p>{supportedOnly?"This puzzle has no editable clue colors. Kropki dots retain their white/black meaning; V/X letters stay black with a white outline.":"This puzzle has no editable artwork colors. V/X letters stay black with a white outline."}</p></section>;
  return <>
    <section className="inspector-section appearance-target"><h2>Color & layers</h2><p>Choose a family or a single mark. Changes appear immediately.</p>
      <label className="select-control">Family<select aria-label="Artwork family" value={family} onChange={e=>{setChosen(e.target.value);setScope("all");}}>{available.map(key=><option key={key} value={key}>{key[0].toUpperCase()+key.slice(1)} · {puzzle[key].filter(item=>editable(key,item)).length}</option>)}</select></label>
      <label className="select-control">Selection<select aria-label="Selected artwork" value={scope} onChange={e=>setScope(e.target.value)}><option value="all">All {family}</option>{items.map(item=><option key={item.id} value={item.id}>{item.id}{item.type?` · ${item.type}`:""}</option>)}</select></label>
      <p className="selection-note">{selected.length} {selected.length===1?"mark":"marks"} selected{selected.length>1?" · Controls show the first mark's values.":""}</p>
    </section>
    {first&&<>
      <section className="inspector-section"><h2>{fillFamily?"Fill & palette":"Line & palette"}</h2>
        {patterned&&!supportedOnly&&<label className="select-control">Paint<select aria-label="Paint style" value={mode} onChange={e=>e.target.value === "solid" ? solid(paint?.colors[0] || color) : changePaint({type:e.target.value})}><option value="solid">Solid color</option><option value="camouflage">Camouflage patches</option><option value="stripes">Stripes</option><option value="gradient">Gradient</option></select></label>}
        <div className="palette-presets">{Object.entries(PALETTES).map(([key,p])=><button key={key} aria-label={`Apply ${p.name} palette`} title={p.name} onClick={()=>palette(key)}><span>{p.colors.map(c=><i key={c} style={{background:c}}/>)}</span><small>{p.name}</small></button>)}</div>
        {mode === "solid" || !patterned ? <label className="paint-swatch"><input aria-label="Artwork color" type="color" value={/^#[0-9a-f]{6}$/i.test(color)?color:"#ffffff"} onInput={e=>solid(e.target.value)} onChange={e=>solid(e.target.value)}/><span>Custom color<small>{color}</small></span></label> : <>
          <div className="paint-colors">{colors.map((c,i)=><label key={i}><input type="color" aria-label={`Pattern color ${i+1}`} value={c} onChange={e=>changePaint({colors:colors.map((value,n)=>n===i?e.target.value:value)})}/><small>{i+1}</small></label>)}</div>
          <label className="range-control"><span>Pattern scale<output>{paint.scale ?? 1}×</output></span><input aria-label="Pattern scale" type="range" min="0.25" max="3" step="0.05" value={paint.scale ?? 1} onChange={e=>changePaint({scale:Number(e.target.value)})}/></label>
          <label className="range-control"><span>Pattern angle<output>{paint.angle ?? 0}°</output></span><input aria-label="Pattern angle" type="range" min="0" max="180" value={paint.angle ?? 0} onChange={e=>changePaint({angle:Number(e.target.value)})}/></label>
          {mode === "camouflage"&&<button className="full-button" onClick={()=>changePaint({seed:((paint.seed ?? 1)+1)>>>0})}>Rearrange patches</button>}
        </>}
        {!supportedOnly&&<label className="range-control"><span>{family === "cages"?"Fill opacity":"Opacity"}<output>{Math.round((first[opacityKey] ?? baseOpacity)*100)}%</output></span><input aria-label="Artwork opacity" type="range" min="0" max="1" step="0.01" value={first[opacityKey] ?? baseOpacity} onChange={e=>patch({[opacityKey]:Number(e.target.value)})}/></label>}
        {!supportedOnly&&["lines","thermos","arrows"].includes(family)&&<label className="range-control"><span>Stroke width<output>{first.width ?? (family === "arrows"?8:18)}</output></span><input aria-label="Artwork stroke width" type="range" min="1" max="40" value={first.width ?? (family === "arrows"?8:18)} onChange={e=>patch({width:Number(e.target.value)})}/></label>}
        {!supportedOnly&&family === "arrows"&&<label className="solution-toggle"><input aria-label="Open arrow bulbs" type="checkbox" checked={first.bulbFill === "none"} onChange={e=>patch({bulbFill:e.target.checked?"none":"#ffffff"})}/>Open bulbs · show artwork beneath</label>}
        {!supportedOnly&&family === "thermos"&&<label className="solution-toggle"><input aria-label="Solid thermometer bulbs" type="checkbox" checked={first.bulbFill === "line"} onChange={e=>patch({bulbFill:e.target.checked?"line":"#ffffff",bulbWidth:e.target.checked?0:6})}/>Match bulb to line paint</label>}
        {!supportedOnly&&family === "lines"&&<>
          <label className="select-control">Endpoints<select aria-label="Line endpoints" value={first.startShape || "default"} onChange={e=>change(item=>{const next={...item};if(e.target.value === "default"){delete next.startShape;delete next.endShape;}else{next.startShape=e.target.value;next.endShape=e.target.value;if(e.target.value === "dot")next.shapeRadius=12;else if(e.target.value !== "none"){next.shapeRadius=24;next.shapeFill="#ffffff";next.shapeWidth=4;}}return next;})}><option value="default">Variant default</option><option value="none">Plain ends</option><option value="dot">Filled dots</option><option value="circle">Open circles</option><option value="diamond">Diamonds</option><option value="square">Squares</option></select></label>
          <label className="solution-toggle"><input aria-label="Central diamond" type="checkbox" checked={first.midShape === "diamond"} onChange={e=>patch({midShape:e.target.checked?"diamond":"none",midFill:"line",midWidth:0,midRadius:12})}/>Central diamond</label>
        </>}
      </section>
      {!supportedOnly&&<section className="inspector-section"><h2>Stacking</h2><label className="select-control">Layer<select aria-label="Artwork layer" value={first.layer || defaultLayer(family)} onChange={e=>patch({layer:e.target.value})}><option value="underlay">Below grid & digits</option><option value="overlay">Above grid, below digits</option><option value="foreground">Above digits</option></select></label>
        <label className="select-control">Order within layer<input className="order-input" aria-label="Artwork order" type="number" step="1" value={first.order ?? DEFAULT_ORDER[family]} onChange={e=>{if(e.target.value!==""&&Number.isFinite(Number(e.target.value)))patch({order:Number(e.target.value)});}}/></label>
        <p>Higher numbers draw on top. Cage fills stay below the grid; this control moves their outlines and totals.</p>
        <button className="full-button" disabled={!previous} onClick={()=>{if(previous){onChange(previous);setPrevious(null);}}}>Undo last appearance change</button>
      </section>}
    </>}
  </>;
}
