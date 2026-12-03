// Shared automatic total placement. Geometry is in 100-unit cells; this is
// artwork only and never changes cage membership, sums, or solve identity.
const point = c => ({x:(Number(c[3])-.5)*100,y:(Number(c[1])-.5)*100});
export function cageLabelObstacles(clues) {
  return clues.filter(c=>['quadruple','kropki-white','kropki-black','xv'].includes(c.type)).map(c=>{
    const points=c.cells.map(point);
    return {id:c.id,x:points.reduce((n,p)=>n+p.x,0)/points.length,y:points.reduce((n,p)=>n+p.y,0)/points.length,
      radius:c.type==='quadruple'?35:c.type==='xv'?24:16};
  });
}
export function labelOverlapsCircle(bounds, circle) {
  const x=Math.max(bounds.left,Math.min(circle.x,bounds.right)),y=Math.max(bounds.top,Math.min(circle.y,bounds.bottom));
  return (x-circle.x)**2+(y-circle.y)**2 < circle.radius**2;
}
export function cageLabelPlacement(cage, clues) {
  const cells=[...cage.cells].sort(),set=new Set(cells),width=String(cage.sum).length*15;
  const top=cells.filter(c=>!set.has(`r${Number(c[1])-1}c${c[3]}`));
  const ordered=[...top,...cells.filter(c=>!top.includes(c))],obstacles=cageLabelObstacles(clues);
  const candidate=(cell,dx,dy)=>{
    const p=point(cell),x=p.x-50+dx,y=p.y-50+dy;
    // Includes the largest player font, its white halo, and a small safety margin.
    const bounds={left:x-4,right:x+width+4,top:y-26,bottom:y+4};
    return {cell,offset:{x:dx,y:dy},x,y,bounds,conflicts:obstacles.filter(c=>labelOverlapsCircle(bounds,c)).map(c=>c.id)};
  };
  // Prefer a conventional top-left position on another top-edge cage cell to
  // moving a total into the center, where the player's digit/notes will go.
  for(const [dx,dy] of [[12,28],[52,28],[12,88],[52,88]]) for(const cell of ordered){
    const c=candidate(cell,dx,dy);if(!c.conflicts.length)return c;
  }
  // A renderer cannot repair arbitrary crowding. Expose it to the visual gate.
  return candidate(cells[0],12,28);
}
