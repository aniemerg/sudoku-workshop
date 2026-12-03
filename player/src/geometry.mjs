// All artwork uses a 900 × 900 board, with 100 units per cell.
export const pointForCell = (ref) => {
  if (ref && typeof ref === "object" && !Array.isArray(ref)) return ref;
  const match = /^r([1-9])c([1-9])$/i.exec(ref);
  return match ? { x: (Number(match[2]) - 0.5) * 100, y: (Number(match[1]) - 0.5) * 100 } : null;
};

export {cageContours} from '../../web/cage-contours.js';

export const DEFAULT_DESIGN = Object.freeze({
  ink: "#111111", paper: "#ffffff", gridWidth: 1.5, boxWidth: 5.8,
  outerWidth: 5.8, digitSize: 64, digitWeight: 400, fontFamily: "Arial, Helvetica, sans-serif", padding: 8,
});

export function designFor(puzzle, overrides = {}) {
  return { ...DEFAULT_DESIGN, ...(puzzle.design || {}), ...overrides };
}

export function proofPadding(puzzle, design) {
  // Authored padding wins when larger; reserve space for stacked outside clues.
  let padding = Math.max(design.padding, design.outerWidth / 2);
  for (const clue of puzzle.clues || []) {
    const p = clue.position || (clue.edge === "left" ? {x: -(clue.offset ?? 29), y:450} : clue.edge === "right" ? {x:900+(clue.offset ?? 29),y:450} : clue.edge === "bottom" ? {x:450,y:900+(clue.offset ?? 29)} : {x:450,y:-(clue.offset ?? 29)});
    const extent = Math.max(clue.size || 28, clue.boxWidth || 0, clue.boxHeight || 0, String(clue.value).length * (clue.size || 28) * 0.65) / 2 + 8;
    padding = Math.max(padding, -(p.x+(clue.dx||0))+extent, p.x+(clue.dx||0)-900+extent, -(p.y+(clue.dy||0))+extent, p.y+(clue.dy||0)-900+extent);
    if (clue.arrow && clue.direction) {
      const vector={N:[0,-1],NE:[1,-1],E:[1,0],SE:[1,1],S:[0,1],SW:[-1,1],W:[-1,0],NW:[-1,-1]}[clue.direction];
      if (vector) {
        const length=Math.hypot(...vector), distance=(clue.arrowStart ?? 28)+(clue.arrowLength ?? 72);
        const x=p.x+vector[0]/length*distance,y=p.y+vector[1]/length*distance;
        const head=(clue.arrowHead ?? 14)+(clue.arrowWidth ?? 5)/2;
        padding=Math.max(padding,-x+head,x-900+head,-y+head,y-900+head);
      }
    }
  }
  return padding;
}

// Trim the shaft to the capsule boundary, so transparent/low-opacity bulbs
// stay open too. Do not depend on an opaque white paint-over to hide the stem.
export function trimArrowShaft(points, bulbs, radius) {
  if (points.length < 2) return [];
  const xs=bulbs.map(p=>p.x), ys=bulbs.map(p=>p.y);
  const minX=Math.min(...xs), maxX=Math.max(...xs), minY=Math.min(...ys), maxY=Math.max(...ys);
  const inside=p=>Math.hypot(p.x-Math.max(minX,Math.min(maxX,p.x)),p.y-Math.max(minY,Math.min(maxY,p.y))) < radius;
  if (!inside(points[0])) return points;
  for(let i=1;i<points.length;i++) {
    if(inside(points[i])) continue;
    const a=points[i-1],b=points[i];
    let lo=0,hi=1;
    for(let step=0;step<40;step++) {
      const t=(lo+hi)/2,p={x:a.x+(b.x-a.x)*t,y:a.y+(b.y-a.y)*t};
      if(inside(p)) lo=t; else hi=t;
    }
    return [{x:a.x+(b.x-a.x)*hi,y:a.y+(b.y-a.y)*hi},...points.slice(i)];
  }
  return [];
}
