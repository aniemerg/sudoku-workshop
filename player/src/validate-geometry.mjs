export function validateGeometry(puzzle) {
  const errors=[];
  function finiteNumbers(value, path="Puzzle") {
    if (typeof value === "number" && !Number.isFinite(value)) errors.push(`${path}: numbers must be finite.`);
    else if (value && typeof value === "object") for (const [key,child] of Object.entries(value)) finiteNumbers(child,`${path}.${key}`);
  }
  finiteNumbers(puzzle);
  const coords=ref=>[Number(ref?.[1]),Number(ref?.[3])];
  for(const key of ["lines","arrows"]) for(const item of puzzle[key] || []) {
    if(item.points && (item.points.length<2 || item.points.some(p=>!Number.isFinite(p.x)||!Number.isFinite(p.y)))) errors.push(`${item.id}: points require at least two finite x/y positions.`);
  }
  for(const key of ["arrows","thermos"]) for(const item of puzzle[key] || []) {
    const root = key === "arrows" ? item.bulb : item.cells?.[0];
    for(const branch of item.branches || []) if(branch[0] !== root) errors.push(`${item.id}: each branch must start at the shared bulb ${root}.`);
  }
  for(const arrow of puzzle.arrows || []) if(arrow.bulbCells?.length) {
    const points=arrow.bulbCells.map(coords),rows=new Set(points.map(p=>p[0])),cols=new Set(points.map(p=>p[1]));
    const along=points.map(p=>rows.size===1?p[1]:p[0]).sort((a,b)=>a-b);
    if((rows.size!==1 && cols.size!==1) || along.some((n,i)=>i>0 && n!==along[i-1]+1)) errors.push(`${arrow.id}: bulbCells must be one contiguous row or column.`);
    if(!arrow.bulbCells.includes(arrow.bulb)) errors.push(`${arrow.id}: bulb must be included in bulbCells.`);
  }
  for(const group of ["dots","bars","markers","borders"]) for(const item of puzzle[group] || []) if(item.between) {
    const [a,b]=item.between.map(coords);
    if(!a || !b || Math.abs(a[0]-b[0])+Math.abs(a[1]-b[1])!==1) errors.push(`${item.id}: between cells must share an edge.`);
  }
  return errors;
}
