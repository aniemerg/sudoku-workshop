// The shared vector renderer: one design file in, one SVG string out.
// It draws artwork only. The Python engine remains the authority on what a clue means.
import {EXTENDED_COLORS, extendedClueSvg, cageOutlineSvg, coveredCellCenters} from './variant-art.js';
import {cellColorsSvg} from './cell-colors.js';
import {sharedArrowEnds, insetSharedArrowTip} from './arrow-tips.js';
import {cageLabelPlacement} from './cage-labels.js';
const xml = (s) =>
  String(s ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const point = (c) => [
  25 + (Number(c[3]) - 1) * 50,
  25 + (Number(c[1]) - 1) * 50,
];
const defaults = {
  whisper: "#52885e",
  renban: "#aa78a0",
  thermo: "#a4b7bc",
  arrow: "#657e84",
  palindrome: "#6f8cb0",
  killer: "#a18b60",
  odd: "#baa58c",
  even: "#9baebe",
  ...EXTENDED_COLORS,
};
export function previewSvg(p) {
  const m = p.preview || p,
    clues = m.constraints || [],
    grid = m.grid || [],
    style = m.appearance?.byClue || {};
  const bulbs = coveredCellCenters(clues);
  const arrowPoints = c => [c.bulb, ...c.cells].map(cell => {
    const [x,y] = point(cell); return {x,y};
  });
  const sharedEnds = sharedArrowEnds(clues.filter(c=>c.type === 'arrow').map(arrowPoints));
  let svg =
    '<svg viewBox="-10 -10 470 470" role="img" aria-label="' +
    xml(p.title) +
    ' puzzle preview"><rect x="0" y="0" width="450" height="450" fill="#fffef9"/>';
  svg += cellColorsSvg(m.appearance?.cellColors, {point});
  const poly = (cells, color, width = 7) =>
    `<polyline points="${cells.map((c) => point(c).join(",")).join(" ")}" fill="none" stroke="${color}" stroke-width="${width}" stroke-linejoin="round" stroke-linecap="round"/>`;
  for (const c of clues) {
    const color = xml(style[c.id]?.color || defaults[c.type] || "#526252");
    svg += extendedClueSvg(c,{point,color,layer:'underlay'});
    if (["whisper", "renban", "palindrome", "thermo"].includes(c.type)) {
      svg += poly(c.cells, color, c.type === "thermo" ? 14 : 7);
      if (c.type === "thermo") {
        const [x, y] = point(c.cells[0]);
        svg += `<circle cx="${x}" cy="${y}" r="12" fill="${color}"/>`;
      }
    }
    if (c.type === "arrow") {
      const points = insetSharedArrowTip(arrowPoints(c),sharedEnds,50);
      // The shaft starts at the circle's edge and the circle is hollow, so a cage fill under
      // the circle stays visible on screen and in print.
      const [x, y] = point(c.bulb);
      const shaft = points.map(p => ({...p}));
      if (shaft.length > 1) {
        const dx = shaft[1].x - shaft[0].x, dy = shaft[1].y - shaft[0].y, len = Math.hypot(dx, dy) || 1, k = Math.min(17, len) / len;
        shaft[0] = {...shaft[0], x: shaft[0].x + dx * k, y: shaft[0].y + dy * k};
      }
      svg += `<polyline points="${shaft.map(p=>`${p.x},${p.y}`).join(' ')}" fill="none" stroke="${color}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>`;
      svg += `<circle cx="${x}" cy="${y}" r="17" fill="none" stroke="${color}" stroke-width="3"/>`;
      const end = points.at(-1), prev = points.at(-2),
        angle = Math.atan2(end.y - prev.y, end.x - prev.x);
      svg += `<path d="M${end.x - 12 * Math.cos(angle - 0.5)},${end.y - 12 * Math.sin(angle - 0.5)}L${end.x},${end.y}L${end.x - 12 * Math.cos(angle + 0.5)},${end.y - 12 * Math.sin(angle + 0.5)}" fill="none" stroke="${color}" stroke-width="3"/>`;
    }
  }
  // Keep parity visible regardless of canonical clue ordering or a shared bulb.
  for (const c of clues) {
    const color = xml(style[c.id]?.color || defaults[c.type] || "#526252");
    if (c.type === "odd" || c.type === "even")
      for (const cell of c.cells) {
        const [x, y] = point(cell);
        const edge = bulbs.has(cell) ? ' stroke="#fffef9" stroke-width="1.5"' : '';
        svg +=
          c.type === "odd"
            ? `<circle cx="${x}" cy="${y}" r="14" fill="${color}" opacity=".6"${edge}/>`
            : `<rect x="${x - 13}" y="${y - 13}" width="26" height="26" fill="${color}" opacity=".6"${edge}/>`;
      }
  }
  for (let i = 0; i <= 9; i++)
    svg += `<path d="M0 ${i * 50}H450 M${i * 50} 0V450" stroke="${i % 3 ? "#c0c5bc" : "#435346"}" stroke-width="${i % 3 ? 0.6 : 2}"/>`;
  let overlays = "";
  for (const c of clues) {
    const color = xml(style[c.id]?.color || defaults[c.type] || "#526252");
    const extended = extendedClueSvg(c,{point,color,layer:'overlay'});
    if (c.type === "nonrepeat") svg += extended;
    else overlays += extended;
    if (c.type === "killer") {
      svg += cageOutlineSvg(c.cells, {point, color});
      const label=cageLabelPlacement(c,clues);
      svg += `<text data-cage-label="${xml(c.id)}" x="${label.x/2}" y="${label.y/2}" font-size="11" fill="#514637" stroke="#fffef9" stroke-width="3" paint-order="stroke">${c.sum}</text>`;
    }
    if (c.type.startsWith("kropki-")) {
      const [a, b] = point(c.cells[0]),
        [x, y] = point(c.cells[1]);
      overlays += `<circle cx="${(a + x) / 2}" cy="${(b + y) / 2}" r="5" fill="${c.type === "kropki-white" ? "#fffef9" : "#3b4940"}" stroke="#3b4940" stroke-width="2"/>`;
    }
  }
  // Keep edge and corner marks above every cage regardless of clue order.
  svg += overlays;
  grid.forEach((row, r) =>
    [...row].forEach((d, c) => {
      if (/[1-9]/.test(d))
        svg += `<text x="${25 + c * 50}" y="${34 + r * 50}" text-anchor="middle" font-family="Arial,sans-serif" font-size="27" fill="#26392e">${d}</text>`;
    }),
  );
  return svg + "</svg>";
}
