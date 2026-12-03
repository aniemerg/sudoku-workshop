// Shared cage contour geometry: one continuous outline per cage.
const pointForCell = ref => {
  if (ref && typeof ref === "object" && !Array.isArray(ref)) return ref;
  const match = /^r([1-9])c([1-9])$/i.exec(ref);
  return match ? {x:(Number(match[2])-0.5)*100,y:(Number(match[1])-0.5)*100} : null;
};

// Trace the actual union, including concave corners, holes and separate islands.
// Keeping each contour continuous also keeps the dash phase continuous.
export function cageContours(refs, inset = 8) {
  const cells = new Set(refs.map(ref => {
    const p = pointForCell(ref);
    return `${Math.floor(p.x / 100)},${Math.floor(p.y / 100)}`;
  }));
  const edges = [];
  const add = (a, b) => edges.push({ a, b });
  for (const key of cells) {
    const [x, y] = key.split(",").map(Number);
    if (!cells.has(`${x},${y-1}`)) add([x,y], [x+1,y]);
    if (!cells.has(`${x+1},${y}`)) add([x+1,y], [x+1,y+1]);
    if (!cells.has(`${x},${y+1}`)) add([x+1,y+1], [x,y+1]);
    if (!cells.has(`${x-1},${y}`)) add([x,y+1], [x,y]);
  }
  const key = p => p.join(",");
  const remaining = new Set(edges);
  const contours = [];
  while (remaining.size) {
    const first = remaining.values().next().value;
    let edge = first;
    const vertices = [];
    do {
      vertices.push(edge.a);
      remaining.delete(edge);
      const dx = edge.b[0] - edge.a[0], dy = edge.b[1] - edge.a[1];
      // At diagonal contacts turn right, keeping islands separate.
      const rank = candidate => {
        const ex = candidate.b[0]-candidate.a[0], ey = candidate.b[1]-candidate.a[1];
        const cross = dx*ey-dy*ex;
        return cross > 0 ? 0 : cross === 0 ? 1 : 2;
      };
      if (key(edge.b) === key(first.a)) break;
      edge = [...remaining].filter(e => key(e.a) === key(edge.b)).sort((a,b) => rank(a)-rank(b))[0];
    } while (edge && edge !== first);
    const corners = vertices.filter((p, i) => {
      const a=vertices[(i+vertices.length-1)%vertices.length], b=vertices[(i+1)%vertices.length];
      return (p[0]-a[0])*(b[1]-p[1]) !== (p[1]-a[1])*(b[0]-p[0]);
    });
    const offset = corners.map((p,i) => {
      const a=corners[(i+corners.length-1)%corners.length], b=corners[(i+1)%corners.length];
      const n1=[-Math.sign(p[1]-a[1]), Math.sign(p[0]-a[0])];
      const n2=[-Math.sign(b[1]-p[1]), Math.sign(b[0]-p[0])];
      return [p[0]*100+(n1[0]+n2[0])*inset, p[1]*100+(n1[1]+n2[1])*inset];
    });
    contours.push(`M ${offset.map(p=>p.join(" ")).join(" L ")} Z`);
  }
  return contours;
}
