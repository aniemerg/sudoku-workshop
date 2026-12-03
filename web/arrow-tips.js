// Drawing-only spacing for arrowheads meeting at one logical endpoint.
// The end remains inside the same cell; no clue cells or rules are changed.
const key = point => `${point.x},${point.y}`;

export function sharedArrowEnds(paths = []) {
  const counts = new Map();
  for (const points of paths || []) {
    if (!Array.isArray(points) || points.length < 2) continue;
    const tip = points.at(-1);
    if (!tip || !Number.isFinite(tip.x) || !Number.isFinite(tip.y)) continue;
    const end = key(tip);
    counts.set(end, (counts.get(end) || 0) + 1);
  }
  return new Set([...counts].filter(([, count]) => count > 1).map(([end]) => end));
}

export function insetSharedArrowTip(points, sharedEnds, cellSize = 100) {
  if (!Array.isArray(points) || points.length < 2) return points;
  const tip = points.at(-1);
  if (!tip || !sharedEnds?.has(key(tip))) return points;
  let before = points.length - 2;
  while (before >= 0 && points[before].x === tip.x && points[before].y === tip.y) before--;
  if (before < 0) return points;
  const previous = points[before], dx = tip.x - previous.x, dy = tip.y - previous.y;
  const length = Math.hypot(dx, dy);
  if (!Number.isFinite(length) || !length || !(cellSize > 0)) return points;
  const distance = Math.min(cellSize * 0.18, length * 0.4);
  return [...points.slice(0, before + 1), {...tip,
    x: tip.x - dx / length * distance,
    y: tip.y - dy / length * distance}];
}
