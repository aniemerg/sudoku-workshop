import {cageContours} from './cage-contours.js';
// Shared geometry and glyphs for the canonical rule expansion. This module
// renders clues; the Python validator/solver remains the semantic authority.
export const EXTENDED_COLORS = {
  xv: '#4f605b', quadruple: '#586b68', diagonal: '#b36e71',
  between: '#ba9750', entropic: '#c18a4e', 'region-sum': '#548e9a',
  nonrepeat: '#8d9690',
  nabner: '#b58b32', modular: '#527db7', zipper: '#b76888',
};
export const EXTENDED_TYPES = Object.keys(EXTENDED_COLORS);
export const EXTENDED_LINE_TYPES = {'region-sum': 'regionSum', entropic: 'entropy', between: 'between', nabner:'nabner', modular:'modular', zipper:'zipper'};
// Cell-centered bulbs/rings can otherwise conceal a parity mark underneath.
export function coveredCellCenters(clues) {
  return new Set(clues.flatMap(c => c.type==='arrow' ? [c.bulb] : c.type==='thermo' ? [c.cells[0]] :
    c.type==='between' ? [c.cells[0],c.cells.at(-1)] : c.type==='zipper' ? [c.cells[Math.floor(c.cells.length/2)]] : []));
}
// Paint only the letter and its narrow halo; a backing tile hides authored fills.
export const XV_GLYPH_STYLE = Object.freeze({fill:'#111111', stroke:'#ffffff', strokeWidth:5, paintOrder:'stroke fill', strokeLinejoin:'round'});
export function isXvMarker(marker) {
  const kind=String(marker?.kind || '').toLowerCase();
  return kind==='v' || kind==='x' || (!kind && /^[VX]$/i.test(String(marker?.label || '').trim()));
}
const coord = cell => [Number(cell[1]), Number(cell[3])];
const box = cell => {const [r,c]=coord(cell);return Math.floor((r-1)/3)*3+Math.floor((c-1)/3);};

export function assertVariantGeometry(clue) {
  if (!EXTENDED_TYPES.includes(clue?.type)) return;
  const fail = message => {throw new Error(`${clue.id || clue.type}: ${message}`);};
  const extra = clue.type === 'xv' ? ['sum'] : clue.type === 'quadruple' ? ['digits'] : [];
  if (Object.keys(clue).some(key => !['id','type','cells',...extra].includes(key))) fail('unsupported clue field');
  if (typeof clue.id !== 'string' || !clue.id.trim()) fail('expected a clue ID');
  const cells = clue.cells;
  if (!Array.isArray(cells) || !cells.length || cells.length > 81 ||
      cells.some(cell => typeof cell !== 'string' || !/^r[1-9]c[1-9]$/.test(cell)) ||
      new Set(cells).size !== cells.length) fail('expected distinct grid cells');
  if (clue.type === 'xv') {
    if (cells.length !== 2 || ![5,10].includes(clue.sum)) fail('V/X needs two cells and sum 5 or 10');
    const [a,b]=cells.map(coord);
    if (Math.abs(a[0]-b[0])+Math.abs(a[1]-b[1])!==1) fail('V/X cells must share an edge');
  } else if (clue.type === 'quadruple') {
    const rows=[...new Set(cells.map(c=>coord(c)[0]))].sort((a,b)=>a-b);
    const cols=[...new Set(cells.map(c=>coord(c)[1]))].sort((a,b)=>a-b);
    if (cells.length!==4 || rows.length!==2 || cols.length!==2 || rows[1]-rows[0]!==1 || cols[1]-cols[0]!==1)
      fail('quadruple cells must be the four cells of one 2×2 square');
    if (!Array.isArray(clue.digits) || !clue.digits.length || clue.digits.length>4 ||
        clue.digits.some(d=>!Number.isInteger(d)||d<1||d>9)) fail('quadruple needs one to four digits');
  } else if (clue.type === 'nonrepeat') {
    if (cells.length>9) fail('non-repeating cage needs one to nine cells');
  } else if (clue.type === 'diagonal') {
    const diagonal = cells.length===9 && (cells.every(c=>coord(c)[0]===coord(c)[1]) || cells.every(c=>coord(c)[0]+coord(c)[1]===10));
    const ordered = cells.every((cell,i)=>!i || Math.abs(coord(cell)[0]-coord(cells[i-1])[0])===1);
    if (!diagonal || !ordered) fail('diagonal must contain the nine cells of one main diagonal in path order');
  } else {
    if (cells.length < (['region-sum','nabner'].includes(clue.type) ? 2 : 3)) fail('line is too short');
    if (clue.type==='nabner' && cells.length>5) fail('Nabner lines have two to five cells');
    if (clue.type==='zipper' && cells.length%2!==1) fail('Zipper lines need an odd number of cells');
    for (let i=1;i<cells.length;i++) {
      const [a,b]=[coord(cells[i-1]),coord(cells[i])];
      if (Math.max(Math.abs(a[0]-b[0]),Math.abs(a[1]-b[1]))>1) fail('line cells must be adjacent');
    }
    if (clue.type==='region-sum' && cells.every(c=>box(c)===box(cells[0]))) fail('region-sum line must cross a box border');
  }
}

// Coordinates are in the player's 100-unit cells. Three/four digits
// use two rows so every glyph fits inside a 30-unit corner circle.
export function quadrupleLayout(count) {
  if (count===1) return {size:34,offsets:[[0,0]]};
  if (count===2) return {size:28,offsets:[[-9,0],[9,0]]};
  if (count===3) return {size:23,offsets:[[-10,-10],[10,-10],[0,11]]};
  if (count===4) return {size:23,offsets:[[-10,-10],[10,-10],[-10,11],[10,11]]};
  throw new Error('A quadruple displays one to four digits.');
}

export function cageOutlineSvg(cells, {point, color, cellSize=50}) {
  if (!/^#[0-9a-f]{6}$/i.test(color)) throw new Error('Expected a six-digit hex clue color.');
  const s=cellSize/100, [ox,oy]=point('r1c1');
  return `<g transform="translate(${ox-50*s} ${oy-50*s}) scale(${s})"><path d="${cageContours(cells,8).join(' ')}" fill="none" stroke="${color}" stroke-width="2" stroke-dasharray="5 4" stroke-linecap="round" stroke-linejoin="round"/></g>`;
}

export function extendedClueSvg(clue, {point, color=EXTENDED_COLORS[clue.type], cellSize=50, layer='all'}) {
  if (!EXTENDED_TYPES.includes(clue.type)) return '';
  assertVariantGeometry(clue);
  if (!/^#[0-9a-f]{6}$/i.test(color)) throw new Error('Expected a six-digit hex clue color.');
  const overlay=['xv','quadruple','nonrepeat'].includes(clue.type);
  if ((layer==='underlay'&&overlay)||(layer==='overlay'&&!overlay)) return '';
  const s=cellSize/100, points=clue.cells.map(point);
  const center=points.reduce(([x,y],[a,b])=>[x+a/points.length,y+b/points.length],[0,0]);
  if (clue.type==='nonrepeat') {
    return cageOutlineSvg(clue.cells, {point, color, cellSize});
  }
  if (clue.type==='xv') {
    const [x,y]=center;
    return `<text class="xv-glyph" x="${x}" y="${y}" dominant-baseline="central" text-anchor="middle" font-family="Arial,sans-serif" font-size="${30*s}" font-weight="700" fill="${XV_GLYPH_STYLE.fill}" stroke="${XV_GLYPH_STYLE.stroke}" stroke-width="${XV_GLYPH_STYLE.strokeWidth*s}" paint-order="${XV_GLYPH_STYLE.paintOrder}" stroke-linejoin="${XV_GLYPH_STYLE.strokeLinejoin}">${clue.sum===5?'V':'X'}</text>`;
  }
  if (clue.type==='quadruple') {
    const [x,y]=center, layout=quadrupleLayout(clue.digits.length);
    return `<g class="quadruple-mark"><circle cx="${x}" cy="${y}" r="${30*s}" fill="#fffef9" stroke="${color}" stroke-width="${3*s}"/>`+
      clue.digits.map((d,i)=>`<text x="${x+layout.offsets[i][0]*s}" y="${y+layout.offsets[i][1]*s}" dominant-baseline="central" text-anchor="middle" font-family="Arial,sans-serif" font-size="${layout.size*s}" font-weight="700" fill="${color}">${d}</text>`).join('')+'</g>';
  }
  if (clue.type==='diagonal') {
    const cells=clue.cells.toSorted((a,b)=>coord(a)[0]-coord(b)[0]), [x,y]=point(cells[0]),[a,b]=point(cells.at(-1));
    return `<line x1="${x}" y1="${y}" x2="${a}" y2="${b}" stroke="${color}" stroke-width="${5*s}" stroke-dasharray="${12*s} ${10*s}" stroke-linecap="round" opacity=".55"/>`;
  }
  const width=clue.type==='between'?10:['entropic','modular','zipper'].includes(clue.type)?14:16;
  const dash=clue.type==='entropic'?`20 20`:clue.type==='modular'?`3 19`:null;
  // Endpoint and centre circles are hollow: the line stops at the circle's edge, so a cage
  // fill or cell colour underneath stays visible inside the circle (on screen and in print).
  const radius=28*s;
  const pull=(from,toward)=>{const dx=toward[0]-from[0],dy=toward[1]-from[1],len=Math.hypot(dx,dy)||1,k=Math.min(radius,len)/len;return [from[0]+dx*k,from[1]+dy*k];};
  const trimmed=(list,start,end)=>{const out=list.map(p=>[...p]);if(out.length<2)return out;if(start)out[0]=pull(list[0],list[1]);if(end)out[out.length-1]=pull(list.at(-1),list.at(-2));return out;};
  const stroke=list=>`<polyline points="${list.map(p=>p.join(',')).join(' ')}" fill="none" stroke="${color}" stroke-width="${width*s}" stroke-linejoin="round" stroke-linecap="round"${dash?` stroke-dasharray="${dash.split(' ').map(v=>Number(v)*s).join(' ')}"`:''}/>`;
  const middle=Math.floor(points.length/2);
  const parts=clue.type==='between'?[trimmed(points,true,true)]
    :clue.type==='zipper'?[trimmed(points.slice(0,middle+1),false,true),trimmed(points.slice(middle),true,false)].filter(list=>list.length>1)
    :[points];
  let result=`<g opacity=".86">`+parts.map(stroke).join('');
  if (clue.type==='between') result += [points[0],points.at(-1)].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="${radius}" fill="none" stroke="${color}" stroke-width="${7*s}"/>`).join('');
  if (clue.type==='zipper') {
    const [x,y]=points[middle];
    result+=`<circle class="zipper-center" cx="${x}" cy="${y}" r="${radius}" fill="none" stroke="${color}" stroke-width="${5*s}"/>`;
  }
  return result+'</g>';
}
