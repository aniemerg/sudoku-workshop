// The canonical model remains authoritative. This adapter only translates artwork.
import {EXTENDED_COLORS, EXTENDED_LINE_TYPES, assertVariantGeometry, coveredCellCenters} from '../../web/variant-art.js';
import {cellColorEntries} from '../../web/cell-colors.js';
import {cageLabelPlacement} from '../../web/cage-labels.js';
export const DEFAULT_COLORS = {thermo:'#a2afa7',killer:'#9b8060',renban:'#a866b0',whisper:'#4d9a62',arrow:'#8a9690','kropki-white':'#ffffff','kropki-black':'#283b39',palindrome:'#7295ad',odd:'#95613c',even:'#798f9e',...EXTENDED_COLORS};
const clone=x=>JSON.parse(JSON.stringify(x));
const HEX=/^#[0-9a-f]{6}$/i;
export function semanticKey(puzzle) {
  let hash=2166136261;
  for(const c of JSON.stringify({grid:puzzle.grid,constraints:puzzle.constraints}))hash=Math.imul(hash^c.charCodeAt(0),16777619);
  return (hash>>>0).toString(16);
}
export function colorFor(puzzle, clue) {return puzzle.appearance?.byClue?.[clue.id]?.color || DEFAULT_COLORS[clue.type];}
export function toLegacy(puzzle) {
  if(puzzle?.schemaVersion!==1 || !Array.isArray(puzzle.constraints))throw new Error('Expected a canonical design file.');
  const next={id:puzzle.id,title:puzzle.title,author:puzzle.author,grid:clone(puzzle.grid),rules:clone(puzzle.rules),tags:[],lines:[],cages:[],thermos:[],arrows:[],dots:[],overlays:[],markers:[],quadruples:[],diagonals:[]};
  next.cellColors = Object.fromEntries(cellColorEntries(puzzle.appearance?.cellColors));
  const bulbs=coveredCellCenters(puzzle.constraints);
  if(puzzle.provenance?.url)next.source={url:puzzle.provenance.url};
  for(const con of puzzle.constraints){
    assertVariantGeometry(con);
    const cells=clone(con.cells),color=colorFor(puzzle,con),id=con.id;
    if(!color)throw new Error('The familiar interface does not support '+con.type+'.');
    if(!HEX.test(color))throw new Error('Expected a six-digit hex clue color.');
    if(['renban','whisper','palindrome'].includes(con.type))next.lines.push({id,type:con.type,cells,color,width:16,opacity:0.86});
    else if(EXTENDED_LINE_TYPES[con.type])next.lines.push({id,type:EXTENDED_LINE_TYPES[con.type],cells,color,width:con.type==='between'?10:['entropic','modular','zipper'].includes(con.type)?14:16,opacity:0.86,
      ...(con.type==='between'?{startShape:'circle',endShape:'circle',shapeFill:'none',shapeRadius:28,shapeWidth:7}:{}),
      ...(con.type==='entropic'?{dash:'20 20'}:{}),
      ...(con.type==='modular'?{dash:'3 19'}:{}),
      ...(con.type==='zipper'?{midShape:'circle',midPoint:{x:(Number(cells[Math.floor(cells.length/2)][3])-.5)*100,y:(Number(cells[Math.floor(cells.length/2)][1])-.5)*100},midRadius:28,midFill:'none',midWidth:5}:{})});
    else if(con.type==='killer'){
      const label=cageLabelPlacement(con,puzzle.constraints);
      next.cages.push({id,cells,sum:con.sum,color,width:1.8,inset:8,dash:'5 4',labelCell:label.cell,labelOffset:label.offset});
    }
    else if(con.type==='nonrepeat')next.cages.push({id,cells,color,width:2,inset:8,dash:'5 4'});
    else if(con.type==='xv')next.markers.push({id,between:cells,kind:con.sum===5?'v':'x',label:con.sum===5?'V':'X',color,fill:'#fffef9',shape:'rect',width:0,boxSize:32,radius:3,size:30,weight:700,dy:10});
    else if(con.type==='quadruple')next.quadruples.push({id,cells,values:clone(con.digits),color,fill:'#fffef9',radius:30,width:3});
    else if(con.type==='diagonal')next.diagonals.push({id,direction:cells.every(c=>c[1]===c[3])?'main':'anti',cells,color,width:5,dash:'12 10',opacity:0.55});
    else if(con.type==='thermo')next.thermos.push({id,cells,color,width:27,bulbRadius:33,bulbFill:'line',bulbWidth:0,opacity:0.75});
    else if(con.type==='arrow')next.arrows.push({id,bulb:con.bulb,path:[con.bulb,...cells],color,width:7,bulbRadius:34,bulbFill:'none',bulbWidth:5});
    else if(con.type.startsWith('kropki-'))next.dots.push({id,kind:con.type.slice(7),between:cells,fill:con.type==='kropki-white'?'#ffffff':'#283b39',stroke:puzzle.appearance?.byClue?.[id]?.color||'#283b39',width:2.5,radius:12});
    else if(['odd','even'].includes(con.type))for(const cell of cells)next.overlays.push({id:`${id}--${cell}`,type:con.type==='odd'?'circle':'rect',cell,radius:con.type==='odd'?25:4,inset:25,fill:color,stroke:color,width:0,opacity:0.42,
      // Opaque bulbs, between endpoints and zipper centers otherwise hide these clues.
      ...(bulbs.has(cell)?{layer:'overlay',stroke:'#ffffff',width:3,opacity:0.72}:{})});
    else throw new Error('The familiar interface does not support '+con.type+'.');
  }
  return next;
}
export function appearanceFromLegacy(next, canonical) {
  const byClue={...canonical.appearance?.byClue};
  for(const con of canonical.constraints){
    if(con.type.startsWith('kropki-'))continue; // White/black filling communicates the relation.
    const family=['renban','whisper','palindrome',...Object.keys(EXTENDED_LINE_TYPES)].includes(con.type)?'lines':({killer:'cages',nonrepeat:'cages',xv:'markers',quadruple:'quadruples',diagonal:'diagonals',thermo:'thermos',arrow:'arrows','kropki-white':'dots','kropki-black':'dots',odd:'overlays',even:'overlays'}[con.type]);
    const marks=(next[family]||[]).filter(item=>item.id===con.id||item.id.startsWith(con.id+'--'));
    const colors=marks.map(item=>['dots','overlays'].includes(family)?item.fill:item.color);
    // Several parity marks can belong to one logical group: keep its palette coherent.
    const color=colors.find(c=>c!==colorFor(canonical,con))||colors[0];
    if(color&&HEX.test(color))byClue[con.id]={color};
  }
  const cellColors = Object.fromEntries(cellColorEntries(next.cellColors === undefined ? canonical.appearance?.cellColors : next.cellColors));
  return {byClue, ...(Object.keys(cellColors).length ? {cellColors} : {})};
}
export function toCanonicalEntries(state={}){
  return Object.fromEntries(Object.entries(state.digits||{}).filter(([key,value])=>/^[0-8],[0-8]$/.test(key)&&/^[1-9]$/.test(String(value))).map(([key,value])=>{const [r,c]=key.split(',').map(Number);return [`r${r+1}c${c+1}`,Number(value)];}));
}
export function toCanonicalMarks(group={}){
  return Object.fromEntries(Object.entries(group).filter(([key])=>/^[0-8],[0-8]$/.test(key)).map(([key,value])=>{const [r,c]=key.split(',').map(Number);return [`r${r+1}c${c+1}`,clone(value)];}));
}
export function notifyParent(message){if(window.parent!==window)window.parent.postMessage(message,window.location.origin);}
