import React, {useState} from "react";
import {cellColorEntries, paintCellColors} from "../../web/cell-colors.js";

const ALL_CELLS=Array.from({length:81},(_,i)=>`r${Math.floor(i/9)+1}c${i%9+1}`);
const countLabel=(count,label)=>`${count} ${label}${count===1?"":"s"}`;

export function CellColorsPanel({puzzle, selected, setSelected, mode, setMode, onChange}) {
  const entries=cellColorEntries(puzzle.cellColors);
  const cages=puzzle.cages || [];
  const cageMode=mode==="cages";
  const cageCells=[...new Set(cages.flatMap(cage=>cage.cells))];
  const filledCages=cages.filter(cage=>cage.cells.some(cell=>puzzle.cellColors?.[cell]));
  const selectedCages=cages.filter(cage=>cage.cells.every(cell=>selected.includes(cell)));
  const [color,setColor]=useState(entries[0]?.[1] || "#e5e7eb");
  const [previous,setPrevious]=useState(null);
  const palette=[...new Set(entries.map(([,value])=>value))];
  function paint(value) {
    setPrevious({...puzzle.cellColors});
    onChange({...puzzle,cellColors:paintCellColors(puzzle.cellColors,selected,value)});
  }
  return <>
    <section className="inspector-section"><h2>{cageMode?"Cage fills":"Individual cell fills"}</h2>
      <label className="select-control">Selection<select aria-label="Fill selection mode" value={mode} onChange={e=>setMode(e.target.value)}><option value="cages">Whole cages</option><option value="cells">Individual cells</option></select></label>
      <p>{cageMode?"Click a cage to select or deselect it. Drag across cages to select several; fills follow their outlines.":"Select individual cells for an intentional visual purpose beyond the cages. Drag to select several cells."}</p>
      {cageMode&&!cages.length&&<p>This puzzle has no cages. Individual cells remain available above.</p>}
      <p className="selection-note" role="status">{cageMode?`${countLabel(selectedCages.length,"cage")} selected · ${countLabel(selected.length,"cell")}`:`${countLabel(selected.length,"cell")} selected · ${entries.length} colored`}</p>
      {!!cages.length&&<label className="select-control">Select a cage<select aria-label="Select cage cells" value="" onChange={e=>{const cage=cages.find(c=>c.id===e.target.value);if(cage)setSelected([...cage.cells]);}}><option value="">Choose a cage…</option>{cages.map(c=><option key={c.id} value={c.id}>{c.id}{c.sum===undefined?' · unsummed':` · total ${c.sum}`}</option>)}</select></label>}
      <div className="cell-selection-actions"><button disabled={cageMode&&!cages.length} onClick={()=>setSelected(cageMode?cageCells:ALL_CELLS)}>{cageMode?"All cages":"All cells"}</button><button disabled={cageMode?!filledCages.length:!entries.length} onClick={()=>setSelected(cageMode?filledCages.flatMap(c=>c.cells):entries.map(([cell])=>cell))}>{cageMode?"Filled cages":"Colored cells"}</button><button disabled={!selected.length} onClick={()=>setSelected([])}>Deselect</button></div>
    </section>
    <section className="inspector-section"><h2>Fill the selection</h2>
      <label className="paint-swatch"><input type="color" aria-label="Cell fill color" value={color} onInput={e=>setColor(e.target.value)} onChange={e=>setColor(e.target.value)}/><span>{cageMode?"Cage fill":"Cell fill"}<small>{color}</small></span></label>
      {!!palette.length&&<div className="cell-paint-palette" aria-label="Colors already on this board">{palette.map(value=><button key={value} aria-label={`Use cell color ${value}`} title={value} style={{background:value}} onClick={()=>setColor(value)}/>)}</div>}
      <button className="full-button" disabled={!selected.length} onClick={()=>paint(color)}>{cageMode?"Paint selected cages":"Paint selected cells"}</button>
      <button className="full-button" disabled={!selected.some(cell=>puzzle.cellColors?.[cell])} onClick={()=>paint(null)}>{cageMode?"Clear selected cage fills":"Clear selected cell colors"}</button>
      <button className="full-button" disabled={previous===null} onClick={()=>{onChange({...puzzle,cellColors:previous});setPrevious(null);}}>Undo fill</button>
      <p>Fills highlight the drawing; they add no rule. Your solving colors stay separate.</p>
    </section>
    {!!puzzle.cages?.length&&<section className="inspector-section"><h2>Cage outlines</h2><button className="full-button" onClick={()=>onChange({...puzzle,cages:puzzle.cages.map(c=>({...c,color:'#111111'}))})}>Make cage outlines black</button><p>Cell fills and cage outlines can use different colors.</p></section>}
  </>;
}
