import React from "react";
import {cellColorEntries} from "../../web/cell-colors.js";
import { usePaint } from "./paint.jsx";
import { cageContours, pointForCell, designFor, proofPadding, trimArrowShaft } from "./geometry.mjs";
import {quadrupleLayout, isXvMarker, XV_GLYPH_STYLE} from '../../web/variant-art.js';
import {sharedArrowEnds, insetSharedArrowTip} from '../../web/arrow-tips.js';
const lineColors = {
  renban: "#8f61d4",
  whisper: "#4d9a62",
  germanWhisper: "#4d9a62",
  palindrome: "#9ca3af",
  regionSum: "#5aa6a6",
  entropy: "#d97706",
  modular: "#2563eb",
  between: "#d1a741",
  lockout: "#d946ef",
  zipper: "#ef4444",
  nabner: "#8b5cf6",
  dutchWhisper: "#f97316",
};

function cellKey(row, col) {
  return `${row},${col}`;
}

function normalizeCellRef(ref) {
  if (Array.isArray(ref)) return cellKey(ref[0] - 1, ref[1] - 1);
  const match = String(ref).match(/^r([1-9])c([1-9])$/i);
  if (!match) return null;
  return cellKey(Number(match[1]) - 1, Number(match[2]) - 1);
}

function normalizeCellKey(ref) {
  if (typeof ref === "string" && /^[0-8],[0-8]$/.test(ref)) return ref;
  return normalizeCellRef(ref);
}

function cellCenter(row, col) {
  return { x: col * 100 + 50, y: row * 100 + 50 };
}

function coordsFromKey(key) {
  return key.split(",").map(Number);
}

export function boundaryPaths(cells, inset = 0) {
  const cellSet = new Set(cells);
  const horizontal = [];
  const vertical = [];

  for (const key of cells) {
    const [row, col] = coordsFromKey(key);
    const left = col * 100 + inset;
    const right = (col + 1) * 100 - inset;
    const top = row * 100 + inset;
    const bottom = (row + 1) * 100 - inset;

    if (!cellSet.has(cellKey(row - 1, col))) horizontal.push({ y: top, start: left, end: right });
    if (!cellSet.has(cellKey(row + 1, col))) horizontal.push({ y: bottom, start: left, end: right });
    if (!cellSet.has(cellKey(row, col - 1))) vertical.push({ x: left, start: top, end: bottom });
    if (!cellSet.has(cellKey(row, col + 1))) vertical.push({ x: right, start: top, end: bottom });
  }

  return [
    ...mergeSegments(horizontal, "y", inset * 2).map(({ y, start, end }) => `M ${start} ${y} L ${end} ${y}`),
    ...mergeSegments(vertical, "x", inset * 2).map(({ x, start, end }) => `M ${x} ${start} L ${x} ${end}`),
  ];
}

function mergeSegments(segments, fixedAxis, gapTolerance = 0) {
  const groups = new Map();

  for (const segment of segments) {
    const key = segment[fixedAxis];
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(segment);
  }

  const merged = [];

  for (const group of groups.values()) {
    group.sort((a, b) => a.start - b.start);
    let current = null;

    for (const segment of group) {
      if (!current) {
        current = { ...segment };
        continue;
      }

      if (segment.start <= current.end + gapTolerance) {
        current.end = Math.max(current.end, segment.end);
      } else {
        merged.push(current);
        current = { ...segment };
      }
    }

    if (current) merged.push(current);
  }

  return merged;
}

function RegionOverlay({ region }) {
  const cells = region.cells.map(normalizeCellRef).filter(Boolean);
  const inset = region.inset ?? 3;
  const size = 100 - 2 * inset;
  const outlineMode = region.outline || "cells";
  const stroke = region.stroke || "none";
  const rects = cells.map((key) => {
    const [row, col] = key.split(",").map(Number);
    return <rect className="region-cell" key={key} x={col * 100 + inset} y={row * 100 + inset} width={size} height={size} rx={region.radius ?? 4} fill={region.color || "#f9d36a"} stroke={outlineMode === "cells" ? stroke : "none"} strokeWidth={outlineMode === "cells" ? region.width ?? 0 : 0} strokeDasharray={region.dash} strokeLinecap={region.cap || "round"} strokeLinejoin={region.join || "round"} opacity={region.opacity ?? 0.34} />;
  });
  const outline = outlineMode === "boundary" && stroke !== "none"
    ? <path className="region-outline" d={cageContours(region.cells, inset).join(" ")} fill="none" stroke={stroke} strokeWidth={region.width || 3} strokeDasharray={region.dash} strokeLinecap={region.cap || "round"} strokeLinejoin={region.join || "round"} opacity="1" />
    : null;
  if (region.label === undefined || region.label === null) return outline ? <g>{rects}{outline}</g> : rects;

  const labelCell = normalizeCellRef(region.labelCell) || cells[0];
  if (!labelCell) return rects;
  const [labelRow, labelCol] = labelCell.split(",").map(Number);
  const labelOffset = region.labelOffset || {};
  const labelX = labelCol * 100 + (labelOffset.x ?? 50);
  const labelY = labelRow * 100 + (labelOffset.y ?? 55);

  return (
    <g>
      {rects}
      {outline}
      <text className="region-label" x={labelX} y={labelY} textAnchor="middle" dominantBaseline="middle" fontSize={region.labelSize || 30} fontWeight={region.labelWeight || 900} fill={region.labelColor || "#1f252d"}>{region.label}</text>
    </g>
  );
}

function DiagonalOverlay({ diagonal }) {
  const color = diagonal.color || "#e36a6a";
  const inset = diagonal.inset ?? 0;
  const edge = diagonal.extent === "grid" ? 0 : 50;
  const start = diagonal.direction === "anti" ? { x: 900 - edge - inset, y: edge + inset } : { x: edge + inset, y: edge + inset };
  const end = diagonal.direction === "anti" ? { x: edge + inset, y: 900 - edge - inset } : { x: 900 - edge - inset, y: 900 - edge - inset };
  return <line x1={start.x} y1={start.y} x2={end.x} y2={end.y} stroke={color} strokeWidth={diagonal.width || 10} strokeLinecap={diagonal.cap || "round"} strokeDasharray={diagonal.dash} opacity={diagonal.opacity ?? 0.46} />;
}

export function FogOverlay({ hiddenCells, fog = [] }) {
  if (!hiddenCells.length) return null;
  const opacity = Math.max(...fog.map((item) => item.opacity ?? 0.78), 0.78);
  const color = fog.find((item) => item.color)?.color || "#2f3642";
  return (
    <svg className="fog-layer" viewBox="0 0 900 900" aria-hidden="true">
      {hiddenCells.map((key) => {
    const [row, col] = key.split(",").map(Number);
        return <rect key={key} x={col * 100 + 1} y={row * 100 + 1} width="98" height="98" fill={color} opacity={opacity} />;
      })}
    </svg>
  );
}

function CustomOverlay({ overlay }) {
  if (overlay.type === "circle") {
    const key = normalizeCellRef(overlay.cell);
    const [row, col] = key.split(",").map(Number);
    const center = cellCenter(row, col);
    return <circle className="overlay-mark overlay-circle" cx={center.x} cy={center.y} r={overlay.radius ?? 30} fill={overlay.fill || "none"} stroke={overlay.stroke || "#222"} strokeWidth={overlay.width ?? 5} strokeDasharray={overlay.dash} strokeLinecap={overlay.cap || "round"} opacity={overlay.opacity ?? 1} />;
  }
  if (overlay.type === "text") {
    const position = overlay.cell ? cellCenter(...coordsFromKey(normalizeCellRef(overlay.cell))) : overlay.position;
    const x = position.x + (overlay.dx || 0);
    const y = position.y + (overlay.dy || 0);
    const transform = overlay.rotate ? `rotate(${overlay.rotate} ${x} ${y})` : undefined;
    return <text className="overlay-mark overlay-text" x={x} y={y} transform={transform} textAnchor="middle" dominantBaseline="middle" fontSize={overlay.size || 28} fontWeight={overlay.weight || 800} fill={overlay.color || "#222"} opacity={overlay.opacity ?? 1}>{overlay.value}</text>;
  }
  if (overlay.type === "rect") {
    const key = normalizeCellRef(overlay.cell);
    const [row, col] = key.split(",").map(Number);
    return <rect className="overlay-mark overlay-rect" x={col * 100 + (overlay.inset ?? 12)} y={row * 100 + (overlay.inset ?? 12)} width={100 - 2 * (overlay.inset ?? 12)} height={100 - 2 * (overlay.inset ?? 12)} rx={overlay.radius ?? 8} fill={overlay.fill || "none"} stroke={overlay.stroke || "#222"} strokeWidth={overlay.width ?? 5} strokeDasharray={overlay.dash} strokeLinecap={overlay.cap || "round"} strokeLinejoin={overlay.join || "round"} opacity={overlay.opacity ?? 1} />;
  }
  if (overlay.type === "diamond" || overlay.type === "triangle") {
    const points = polygonOverlayPoints(overlay);
    if (!points.length) return null;
    return <polygon className={`overlay-mark overlay-${overlay.type}`} points={points.map((point) => `${point.x},${point.y}`).join(" ")} fill={overlay.fill || "none"} stroke={overlay.stroke || "#222"} strokeWidth={overlay.width ?? 5} strokeDasharray={overlay.dash} strokeLinecap={overlay.cap || "round"} opacity={overlay.opacity ?? 1} strokeLinejoin={overlay.join || "round"} />;
  }
  return null;
}

function polygonOverlayPoints(overlay) {
  const key = normalizeCellRef(overlay.cell);
  if (!key) return [];
  const [row, col] = coordsFromKey(key);
  const center = cellCenter(row, col);
  const radius = overlay.radius || (overlay.inset ? 50 - overlay.inset : 28);
  if (overlay.type === "diamond") {
    return [
      { x: center.x, y: center.y - radius },
      { x: center.x + radius, y: center.y },
      { x: center.x, y: center.y + radius },
      { x: center.x - radius, y: center.y },
    ];
  }
  const direction = String(overlay.direction || "N").toUpperCase();
  const top = { x: center.x, y: center.y - radius };
  const right = { x: center.x + radius, y: center.y + radius };
  const bottom = { x: center.x, y: center.y + radius };
  const left = { x: center.x - radius, y: center.y + radius };
  if (direction === "S") return [bottom, { x: center.x - radius, y: center.y - radius }, { x: center.x + radius, y: center.y - radius }];
  if (direction === "E") return [{ x: center.x + radius, y: center.y }, { x: center.x - radius, y: center.y - radius }, { x: center.x - radius, y: center.y + radius }];
  if (direction === "W") return [{ x: center.x - radius, y: center.y }, { x: center.x + radius, y: center.y - radius }, { x: center.x + radius, y: center.y + radius }];
  return [top, right, left];
}

function pathsFor(item, key = "cells") {
  return [item.points || (item[key] || []).map(pointForCell), ...(item.branches || []).map(path=>path.map(pointForCell))].filter(path=>path.length);
}
function midpoint(points, fraction = 0.5) {
  const lengths=points.slice(1).map((p,i)=>Math.hypot(p.x-points[i].x,p.y-points[i].y));
  let remaining=lengths.reduce((a,b)=>a+b,0)*fraction;
  for(let i=0;i<lengths.length;i++) {
    if(remaining<=lengths[i]) { const t=lengths[i]?remaining/lengths[i]:0;return {x:points[i].x+(points[i+1].x-points[i].x)*t,y:points[i].y+(points[i+1].y-points[i].y)*t}; }
    remaining-=lengths[i];
  }
  return points.at(-1);
}
// Hollow markers ("none" fill) must not have the line drawn through them:
// the line stops at the marker's edge so artwork beneath stays visible.
function pullEnd(points, radius, fromEnd) {
  const out = fromEnd ? [...points].reverse() : [...points];
  if (out.length < 2 || !(radius > 0)) return points;
  const d = Math.hypot(out[1].x-out[0].x, out[1].y-out[0].y);
  if (d <= radius) return points;
  out[0] = {x:out[0].x+(out[1].x-out[0].x)*radius/d, y:out[0].y+(out[1].y-out[0].y)*radius/d};
  return fromEnd ? out.reverse() : out;
}
function splitAround(points, centre, radius) {
  const at = points.findIndex(p=>Math.abs(p.x-centre.x)<0.01 && Math.abs(p.y-centre.y)<0.01);
  if (at <= 0 || at >= points.length-1) return [points];
  return [pullEnd(points.slice(0,at+1),radius,true), pullEnd(points.slice(at),radius,false)];
}
export function hollowLineSegments(line, paths, startShape, endShape) {
  const hollowEnds = line.shapeFill === "none", r = line.shapeRadius ?? 28;
  const open = shape => hollowEnds && (shape === "circle" || shape === "square" || shape === "diamond");
  let out = paths.map(path=>{
    let next = open(startShape) ? pullEnd(path,r,false) : path;
    return open(endShape) ? pullEnd(next,r,true) : next;
  });
  if (line.midShape && line.midShape !== "none" && (line.midFill ?? line.shapeFill) === "none" && line.midPoint)
    out = out.flatMap(path=>splitAround(path,line.midPoint,line.midRadius ?? r));
  return out;
}
function LineOverlay({ line }) {
  const paths = pathsFor(line), points=paths[0];
  const paint = usePaint(line.paint, line.color || lineColors[line.type] || "#7b4dd6");
  const stroke = paint.color;
  const startShape = line.startShape || (line.type === "between" ? "circle" : line.type === "lockout" ? "diamond" : "none");
  const endShape = line.endShape || (line.type === "between" ? "circle" : line.type === "lockout" ? "diamond" : "none");
  return <g className="line-composite" opacity={line.opacity ?? 0.86}>
    {paint.defs}
    {hollowLineSegments(line,paths,startShape,endShape).map((path,i)=><polyline key={i} points={path.map(p=>`${p.x},${p.y}`).join(" ")} fill="none" stroke={stroke} strokeWidth={line.width ?? 18} strokeLinecap={line.cap || "round"} strokeLinejoin={line.join || "round"} strokeDasharray={line.dash}/>)}
    {paths.map((path,i)=><g key={i}>
      <LineEndpointShape line={line} point={path[0]} shape={startShape} stroke={stroke} position="start"/>
      <LineEndpointShape line={line} point={path.at(-1)} shape={endShape} stroke={stroke} position="end"/>
    </g>)}
    {line.midShape && <LineEndpointShape line={line} point={line.midPoint || midpoint(points,line.midPosition ?? 0.5)} shape={line.midShape} stroke={stroke} position="middle"/>}
  </g>;
}

function LineEndpointShape({ line, point, shape, stroke, position }) {
  if (!point || shape === "none") return null;
  const marker = position === "middle" ? {...line,shapeRadius:line.midRadius ?? line.shapeRadius,shapeFill:line.midFill ?? line.shapeFill,shapeWidth:line.midWidth ?? line.shapeWidth} : line;
  const radius = marker.shapeRadius ?? (line.type === "between" ? 28 : 30);
  const fill = marker.shapeFill === "line" || shape === "dot" ? stroke : marker.shapeFill || (line.type === "between" ? "#fff4bf" : "#ffffff");
  const shapeStroke = line.shapeStroke || stroke;
  const width = shape === "dot" ? 0 : marker.shapeWidth ?? (line.type === "between" ? 8 : 7);
  const props = {className:`line-endpoint line-endpoint-${position} line-endpoint-${shape}`,fill,stroke:shapeStroke,strokeWidth:width};
  if (shape === "circle" || shape === "dot") return <circle {...props} cx={point.x} cy={point.y} r={radius}/>;
  if (shape === "square") return <rect {...props} x={point.x-radius} y={point.y-radius} width={radius*2} height={radius*2} rx="4"/>;
  if (shape === "diamond") return <polygon {...props} points={`${point.x},${point.y-radius} ${point.x+radius},${point.y} ${point.x},${point.y+radius} ${point.x-radius},${point.y}`} strokeLinejoin="round"/>;
  return null;
}

function CageOverlay({ cage }) {
  const cells = cage.cells.map(normalizeCellRef).filter(Boolean);
  if (!cells.length) return null;
  const label = cage.label ?? cage.sum;
  const inset = cage.inset ?? 8;
  const stroke = cage.color || "#444";
  const rows = cells.map((key) => Number(key.split(",")[0]));
  const cols = cells.map((key) => Number(key.split(",")[1]));
  const defaultLabelRow = Math.min(...rows);
  const defaultLabelCol = Math.min(...cols.filter((col, index) => rows[index] === defaultLabelRow));
  const labelCell = normalizeCellRef(cage.labelCell);
  const [labelRow, labelCol] = labelCell ? labelCell.split(",").map(Number) : [defaultLabelRow, defaultLabelCol];
  const labelOffset = cage.labelOffset || {};
  const labelX = labelCol * 100 + (labelOffset.x ?? inset + 4);
  const labelY = labelRow * 100 + (labelOffset.y ?? inset + 20);
  const paths = cageContours(cage.cells, inset);
  const fillOpacity = cage.fillOpacity ?? 0.18;
  return (
    <g>
      <path className="cage-outline" d={paths.join(" ")} fill="none" stroke={stroke} strokeWidth={cage.width || 3} strokeDasharray={cage.dash || "10 7"} strokeLinecap={cage.cap || "round"} strokeLinejoin="round" opacity={cage.opacity ?? 1} />
      {label !== undefined ? <text data-cage-label={cage.id} x={labelX} y={labelY} fontSize={cage.labelSize || 24} fontWeight={cage.labelWeight ?? 400} stroke={cage.labelBackground || "#fff"} strokeWidth="6" paintOrder="stroke" strokeLinejoin="round" fill={cage.labelColor || cage.color || "#222"}>{label}</text> : null}
    </g>
  );
}

function BorderOverlay({ border }) {
  const line = borderLine(border);
  if (!line) return null;
  return (
    <line
      className="border-mark"
      x1={line.x1}
      y1={line.y1}
      x2={line.x2}
      y2={line.y2}
      stroke={border.color || "#111"}
      strokeWidth={border.width || 10}
      strokeDasharray={border.dash}
      strokeLinecap={border.cap || "round"}
      opacity={border.opacity ?? 0.95}
    />
  );
}

function borderLine(border) {
  const trim = border.trim || 0;
  if (border.between) {
    const [a, b] = border.between.map(normalizeCellRef);
    if (!a || !b) return null;
    const [ar, ac] = coordsFromKey(a);
    const [br, bc] = coordsFromKey(b);
    if (ar === br && Math.abs(ac - bc) === 1) {
      const x = Math.max(ac, bc) * 100;
      return { x1: x, y1: ar * 100 + trim, x2: x, y2: (ar + 1) * 100 - trim };
    }
    if (ac === bc && Math.abs(ar - br) === 1) {
      const y = Math.max(ar, br) * 100;
      return { x1: ac * 100 + trim, y1: y, x2: (ac + 1) * 100 - trim, y2: y };
    }
    return null;
  }

  const key = normalizeCellRef(border.cell);
  if (!key) return null;
  const [row, col] = coordsFromKey(key);
  const left = col * 100 + trim;
  const right = (col + 1) * 100 - trim;
  const top = row * 100 + trim;
  const bottom = (row + 1) * 100 - trim;
  if (border.edge === "top") return { x1: left, y1: row * 100, x2: right, y2: row * 100 };
  if (border.edge === "bottom") return { x1: left, y1: (row + 1) * 100, x2: right, y2: (row + 1) * 100 };
  if (border.edge === "left") return { x1: col * 100, y1: top, x2: col * 100, y2: bottom };
  if (border.edge === "right") return { x1: (col + 1) * 100, y1: top, x2: (col + 1) * 100, y2: bottom };
  return null;
}

function DotOverlay({ dot }) {
  const [a, b] = dot.between.map(normalizeCellRef);
  const [ar, ac] = a.split(",").map(Number);
  const [br, bc] = b.split(",").map(Number);
  const ca = cellCenter(ar, ac);
  const cb = cellCenter(br, bc);
  return (
    <circle
      className="dot-mark"
      cx={(ca.x + cb.x) / 2}
      cy={(ca.y + cb.y) / 2}
      r={dot.radius || 18}
      fill={dot.fill || dot.color || (dot.kind === "white" ? "#fff" : "#111")}
      stroke={dot.stroke || "#222"}
      strokeWidth={dot.width ?? 4}
      opacity={dot.opacity ?? 1}
    />
  );
}

function BarOverlay({ bar }) {
  const [a, b] = bar.between.map(normalizeCellRef);
  const [ar, ac] = a.split(",").map(Number);
  const [br, bc] = b.split(",").map(Number);
  const ca = cellCenter(ar, ac);
  const cb = cellCenter(br, bc);
  const mid = { x: (ca.x + cb.x) / 2, y: (ca.y + cb.y) / 2 };
  const dx = cb.x - ca.x;
  const dy = cb.y - ca.y;
  const distance = Math.hypot(dx, dy) || 1;
  const perp = { x: -dy / distance, y: dx / distance };
  const length = bar.length || 54;
  const start = { x: mid.x - (perp.x * length) / 2, y: mid.y - (perp.y * length) / 2 };
  const end = { x: mid.x + (perp.x * length) / 2, y: mid.y + (perp.y * length) / 2 };
  return <line className="bar-mark" x1={start.x} y1={start.y} x2={end.x} y2={end.y} stroke={bar.color || "#111"} strokeWidth={bar.width || 11} strokeLinecap={bar.cap || "round"} strokeDasharray={bar.dash} opacity={bar.opacity ?? 0.95} />;
}

function QuadrupleOverlay({ quadruple }) {
  const cells = quadruple.cells.map(normalizeCellRef).filter(Boolean);
  const points = cells.map((key) => {
    const [row, col] = key.split(",").map(Number);
    return cellCenter(row, col);
  });
  if (!points.length) return null;
  const x = points.reduce((sum, point) => sum + point.x, 0) / points.length;
  const y = points.reduce((sum, point) => sum + point.y, 0) / points.length;
  const values = Array.isArray(quadruple.values) ? quadruple.values.join("") : String(quadruple.values || quadruple.value || "");
  const compact=Array.isArray(quadruple.values)&&quadruple.values.length>=1&&quadruple.values.length<=4 ? quadrupleLayout(quadruple.values.length) : null;
  return (
    <g>
      <circle cx={x} cy={y} r={quadruple.radius || 30} fill={quadruple.fill || "#fff"} stroke={quadruple.color || "#222"} strokeWidth={quadruple.width || 4} />
      {compact ? quadruple.values.map((value,i)=><text key={i} x={x+compact.offsets[i][0]} y={y+compact.offsets[i][1]} textAnchor="middle" dominantBaseline="central" fontFamily="Arial,sans-serif" fontSize={quadruple.size || compact.size} fontWeight="700" fill={quadruple.color || "#222"}>{value}</text>) :
        <text x={x} y={y + 10} textAnchor="middle" fontSize={quadruple.size || 28} fontWeight="900" fill={quadruple.color || "#222"}>{values}</text>}
    </g>
  );
}

function InequalityOverlay({ inequality }) {
  const greater = normalizeCellRef(inequality.greater);
  const lesser = normalizeCellRef(inequality.lesser);
  if (!greater || !lesser) return null;
  const [greaterRow, greaterCol] = greater.split(",").map(Number);
  const [lesserRow, lesserCol] = lesser.split(",").map(Number);
  const greaterCenter = cellCenter(greaterRow, greaterCol);
  const lesserCenter = cellCenter(lesserRow, lesserCol);
  const x = (greaterCenter.x + lesserCenter.x) / 2;
  const y = (greaterCenter.y + lesserCenter.y) / 2;
  const rotation = Math.atan2(lesserCenter.y - greaterCenter.y, lesserCenter.x - greaterCenter.x) * (180 / Math.PI);
  const size = inequality.size || 31;
  const spread = inequality.spread || 21;
  return (
    <g transform={`translate(${x} ${y}) rotate(${rotation})`} fill="none" stroke={inequality.color || "#222"} strokeWidth={inequality.width || 7} strokeLinecap={inequality.cap || "round"} strokeLinejoin="round" opacity={inequality.opacity ?? 1}>
      <path d={`M ${-size / 2} ${-spread / 2} L ${size / 2} 0 L ${-size / 2} ${spread / 2}`} />
    </g>
  );
}

function ArrowOverlay({ arrow, phase = "shaft", sharedEnds }) {
  const paint = usePaint(arrow.paint, arrow.color || "#a1a1a1");
  const width = arrow.width ?? 8, radius = arrow.bulbRadius ?? 40;
  const bulbs = (arrow.bulbCells || [arrow.bulb]).map(pointForCell);
  const xs = bulbs.map(p=>p.x), ys = bulbs.map(p=>p.y);
  const paths = pathsFor(arrow,"path").map(points=> {
    const shaft = trimArrowShaft(points,bulbs,radius);
    return arrow.head === false ? shaft : insetSharedArrowTip(shaft,sharedEnds,100);
  });
  return <g className={phase === "bulb" ? "arrow-bulb-group" : "arrow-shaft"} fill="none" stroke={paint.color} strokeLinecap={arrow.cap || "butt"} strokeLinejoin={arrow.join || "miter"} opacity={arrow.opacity ?? 1}>
    {paint.defs}
    {phase === "bulb" ? <rect className="arrow-bulb" x={Math.min(...xs)-radius} y={Math.min(...ys)-radius} width={Math.max(...xs)-Math.min(...xs)+radius*2} height={Math.max(...ys)-Math.min(...ys)+radius*2} rx={radius} fill={arrow.bulbFill || "#fff"} strokeWidth={arrow.bulbWidth ?? width}/> : paths.map((points,i)=><g key={i}>
      <polyline points={points.map(p=>`${p.x},${p.y}`).join(" ")} strokeWidth={width} strokeDasharray={arrow.dash}/>
      {arrow.head !== false && points.length>=2 && <path d={arrowHeadPath(points.at(-2),points.at(-1),arrow.headSize ?? 32,arrow.headAngle ?? 90)} strokeWidth={width}/>}
    </g>)}
  </g>;
}

function arrowHeadPath(previous, tip, size, degrees = 60) {
  const angle = Math.atan2(tip.y - previous.y, tip.x - previous.x);
  const left = {
    x: tip.x - size * Math.cos(angle - degrees * Math.PI / 360),
    y: tip.y - size * Math.sin(angle - degrees * Math.PI / 360),
  };
  const right = {
    x: tip.x - size * Math.cos(angle + degrees * Math.PI / 360),
    y: tip.y - size * Math.sin(angle + degrees * Math.PI / 360),
  };
  return `M ${left.x} ${left.y} L ${tip.x} ${tip.y} L ${right.x} ${right.y}`;
}

function ThermoOverlay({ thermo }) {
  const paths = pathsFor(thermo), bulb=paths[0]?.[0];
  const paint = usePaint(thermo.paint, thermo.color || "#9ca3af");
  if (!bulb) return null;
  return <g className="thermo-composite" fill="none" stroke={paint.color} strokeLinecap="round" strokeLinejoin="round" opacity={thermo.opacity ?? 0.74}>
    {paint.defs}
    {paths.map((points,i)=><polyline key={i} points={points.map(p=>`${p.x},${p.y}`).join(" ")} strokeWidth={thermo.width ?? 18}/>)}
    <circle cx={bulb.x} cy={bulb.y} r={thermo.bulbRadius ?? 34} fill={thermo.bulbFill === "line" ? paint.color : thermo.bulbFill || "#f7f8fa"} strokeWidth={thermo.bulbWidth ?? 12}/>
  </g>;
}

function MarkerOverlay({ marker }) {
  const [a, b] = marker.between.map(normalizeCellRef);
  const [ar, ac] = a.split(",").map(Number);
  const [br, bc] = b.split(",").map(Number);
  const ca = cellCenter(ar, ac);
  const cb = cellCenter(br, bc);
  const label = marker.label || marker.kind?.toUpperCase();
  const xv = isXvMarker(marker);
  const x = (ca.x + cb.x) / 2;
  const y = (ca.y + cb.y) / 2;
  const shape = marker.shape || "rect";
  const boxSize = marker.boxSize || 44;
  const stroke = marker.stroke || marker.color || "#222";
  const fill = marker.fill || "#fff";
  const width = marker.width ?? 4;
  const opacity = marker.opacity ?? 1;
  const transform = marker.rotate ? `rotate(${marker.rotate} ${x} ${y})` : undefined;
  return (
    <g className="marker-mark" opacity={opacity} transform={transform}>
      {xv ? <rect className="xv-hit-target" x={x - boxSize / 2} y={y - boxSize / 2} width={boxSize} height={boxSize} fill="transparent" stroke="none" /> : null}
      {!xv && shape === "circle" ? <circle cx={x} cy={y} r={marker.radius || boxSize / 2} fill={fill} stroke={stroke} strokeWidth={width} /> : null}
      {!xv && shape === "rect" ? <rect x={x - boxSize / 2} y={y - boxSize / 2} width={boxSize} height={boxSize} rx={marker.radius ?? 6} fill={fill} stroke={stroke} strokeWidth={width} /> : null}
      <text className={xv ? "xv-glyph" : undefined} x={x + (marker.dx || 0)} y={y + (marker.dy ?? 13)} textAnchor="middle" fontSize={marker.size || 34} fontWeight={marker.weight || 900} {...(xv ? XV_GLYPH_STYLE : {fill:marker.color || "#222"})}>{label}</text>
    </g>
  );
}

function ClueOverlay({ clue }) {
  const position = clue.cell ? cluePositionFromCell(clue.cell, clue.edge, clue.offset) : clue.position;
  if (!position) return null;
  const textX = position.x + (clue.dx || 0);
  const textY = position.y + (clue.dy || 0);
  const boxWidth = clue.boxWidth || 52;
  const boxHeight = clue.boxHeight || 38;
  const showBackground = clue.fill || clue.stroke;
  const transform = clue.rotate ? `rotate(${clue.rotate} ${textX} ${textY})` : undefined;
  return (
    <g fill="none" stroke={clue.color || "#1f252d"} strokeLinecap="round" strokeLinejoin="round">
      {clue.arrow && clue.direction ? <ClueArrow position={position} direction={clue.direction} clue={clue} /> : null}
      <g transform={transform}>
        {showBackground ? <rect className="clue-background" x={textX - boxWidth / 2} y={textY - boxHeight / 2} width={boxWidth} height={boxHeight} rx={clue.radius ?? 6} fill={clue.fill || "none"} stroke={clue.stroke || "none"} strokeWidth={clue.boxStrokeWidth || 3} opacity={clue.opacity ?? 1} /> : null}
        <text x={textX} y={textY} textAnchor="middle" dominantBaseline="middle" fontSize={clue.size || 28} fontWeight={clue.weight || 900} fill={clue.color || "#1f252d"}>{clue.value}</text>
      </g>
    </g>
  );
}

function ClueArrow({ position, direction, clue }) {
  const vector = directionVector(direction);
  if (!vector) return null;
  const startDistance = clue.arrowStart || 28;
  const length = clue.arrowLength || 72;
  const start = { x: position.x + vector.x * startDistance, y: position.y + vector.y * startDistance };
  const end = { x: position.x + vector.x * (startDistance + length), y: position.y + vector.y * (startDistance + length) };
  const angle = Math.atan2(vector.y, vector.x);
  const headSize = clue.arrowHead || 14;
  const left = {
    x: end.x - headSize * Math.cos(angle - Math.PI / 6),
    y: end.y - headSize * Math.sin(angle - Math.PI / 6),
  };
  const right = {
    x: end.x - headSize * Math.cos(angle + Math.PI / 6),
    y: end.y - headSize * Math.sin(angle + Math.PI / 6),
  };
  return (
    <g strokeWidth={clue.arrowWidth || 5}>
      <line x1={start.x} y1={start.y} x2={end.x} y2={end.y} />
      <path d={`M ${left.x} ${left.y} L ${end.x} ${end.y} L ${right.x} ${right.y}`} />
    </g>
  );
}

function directionVector(direction) {
  const vectors = {
    N: [0, -1],
    NE: [1, -1],
    E: [1, 0],
    SE: [1, 1],
    S: [0, 1],
    SW: [-1, 1],
    W: [-1, 0],
    NW: [-1, -1],
  };
  const vector = vectors[String(direction).toUpperCase()];
  if (!vector) return null;
  const length = Math.hypot(vector[0], vector[1]);
  return { x: vector[0] / length, y: vector[1] / length };
}

function cluePositionFromCell(ref, edge = "top", offset) {
  const key = normalizeCellRef(ref);
  if (!key) return null;
  const [row, col] = key.split(",").map(Number);
  const center = cellCenter(row, col);
  const distance = offset ?? 29;
  if (edge === "top") return { x: center.x, y: -distance };
  if (edge === "bottom") return { x: center.x, y: 900 + distance };
  if (edge === "left") return { x: -distance, y: center.y };
  if (edge === "right") return { x: 900 + distance, y: center.y };
  return center;
}


const COMPONENTS = {
  diagonals: DiagonalOverlay, regions: RegionOverlay, overlays: CustomOverlay,
  lines: LineOverlay, thermos: ThermoOverlay, cages: CageOverlay,
  borders: BorderOverlay, dots: DotOverlay, bars: BarOverlay,
  quadruples: QuadrupleOverlay, inequalities: InequalityOverlay,
  markers: MarkerOverlay, clues: ClueOverlay,
};
const PROPS = { diagonals:"diagonal", regions:"region", overlays:"overlay", lines:"line", thermos:"thermo", cages:"cage", borders:"border", dots:"dot", bars:"bar", quadruples:"quadruple", inequalities:"inequality", markers:"marker", clues:"clue" };
const BACKGROUND = new Set(["diagonals", "regions", "overlays", "lines", "thermos"]);

export const DEFAULT_ORDER = Object.fromEntries(Object.keys(COMPONENTS).map((key,i)=>[key,i*10]));
Object.assign(DEFAULT_ORDER,{arrows:150,graphics:160});
export function defaultLayer(collection) { return BACKGROUND.has(collection) || collection === "arrows" || collection === "graphics" ? "underlay" : "overlay"; }

function CageFill({ cage }) {
  const paint=usePaint(cage.fillPaint,cage.fill);
  return <g>{paint.defs}<path className="cage-fill" d={cageContours(cage.cells,cage.fillInset ?? cage.inset ?? 8).join(" ")} fill={paint.color} fillRule="evenodd" opacity={cage.fillOpacity ?? 0.18}/></g>;
}

export function ArtworkLayer({ puzzle, layer }) {
  const entries=[];
  const sharedEnds = sharedArrowEnds((puzzle.arrows || []).filter(arrow=>arrow.head !== false).flatMap(arrow=>pathsFor(arrow,"path")));
  const add=(key,order,element)=>entries.push({key,order,element});
  if(layer === "underlay") for(const cage of puzzle.cages || []) if(cage.fill || cage.fillPaint) add(`fill-${cage.id}`,cage.fillOrder ?? -1000,<CageFill cage={cage}/>);
  for(const [collection,Component] of Object.entries(COMPONENTS)) for(const item of puzzle[collection] || []) {
    if((item.layer || defaultLayer(collection)) === layer) add(`${collection}-${item.id}`,item.order ?? DEFAULT_ORDER[collection],<g data-primitive={collection} data-id={item.id}><Component {...{[PROPS[collection]]:item}}/></g>);
  }
  for(const arrow of puzzle.arrows || []) if((arrow.layer || "underlay") === layer) {
    add(`shaft-${arrow.id}`,arrow.order ?? 150,<g data-primitive="arrows" data-id={arrow.id}><ArrowOverlay arrow={arrow} phase="shaft" sharedEnds={sharedEnds}/></g>);
    add(`bulb-${arrow.id}`,(arrow.order ?? 150)+0.001,<ArrowOverlay arrow={arrow} phase="bulb"/>);
  }
  for(const graphic of puzzle.graphics || []) if((graphic.layer || "underlay") === layer) add(`graphic-${graphic.id}`,graphic.order ?? 160,<Graphic graphic={graphic}/>);
  return <g data-layer={layer}>{entries.sort((a,b)=>a.order-b.order).map(entry=><React.Fragment key={entry.key}>{entry.element}</React.Fragment>)}</g>;
}

function Graphic({ graphic: g }) {
  const props={fill:g.fill ?? "none",stroke:g.stroke ?? "none",strokeWidth:g.width ?? 2,strokeDasharray:g.dash,strokeLinecap:g.cap || "round",strokeLinejoin:g.join || "round",opacity:g.opacity ?? 1};
  const p=g.position || {x:0,y:0};
  const transform=`translate(${p.x} ${p.y}) rotate(${g.rotate || 0}) scale(${g.scale ?? 1})`;
  return <g className="free-graphic" data-id={g.id} transform={transform} {...props}>
    {g.type === "path" && <path d={g.d} fillRule={g.fillRule || "nonzero"} />}
    {g.type === "ellipse" && <ellipse rx={g.rx} ry={g.ry} />}
    {g.type === "rect" && <rect x={-(g.w/2)} y={-(g.h/2)} width={g.w} height={g.h} rx={g.radius || 0} />}
    {g.type === "polygon" && <polygon points={g.points.map(p=>`${p.x},${p.y}`).join(" ")} />}
    {g.type === "text" && <text textAnchor={g.anchor || "middle"} dominantBaseline="central" fontSize={g.size || 28} fontWeight={g.weight || 400} fontFamily={g.fontFamily} fill={g.fill || "#111"} stroke="none">{g.value}</text>}
  </g>;
}

export function GridLines({ design }) {
  return <g className="grid-lines" fill="none" stroke={design.ink}>
    {Array.from({length:8}, (_,i)=>i+1).map(i=><path key={i} d={`M ${i*100} 0 V 900 M 0 ${i*100} H 900`} strokeWidth={i%3 === 0 ? design.boxWidth : design.gridWidth} />)}
    <rect width="900" height="900" strokeWidth={design.outerWidth} />
  </g>;
}

export function CellBackgrounds({colors}) {
  return <g data-authored-cell-colors>{cellColorEntries(colors).map(([cell,color])=>{
    const p=pointForCell(cell);
    return <rect key={cell} data-cell-color={cell} x={p.x-50} y={p.y-50} width="100" height="100" fill={color}/>;
  })}</g>;
}

export function PuzzleSvg({ puzzle, design: overrides, className, svgRef, showSolution=false, selectedCells=[], onCellPointerDown, onCellPointerEnter }) {
  const design=designFor(puzzle, overrides);
  const padding=proofPadding(puzzle, design), extent=900+padding*2;
  const initial=puzzle.initialState || {};
  const digitAt=(r,c)=> {
    const given=puzzle.grid[r][c];
    return showSolution && puzzle.solution ? puzzle.solution[r][c] : /[1-9]/.test(given) ? given : initial.digits?.[`r${r+1}c${c+1}`];
  };
  const revealed=[];
  for(let r=0;r<9;r++) for(let c=0;c<9;c++) if (/[1-9]/.test(puzzle.grid[r][c]) || (digitAt(r,c) && digitAt(r,c) === puzzle.solution?.[r]?.[c])) revealed.push([r,c]);
  return <svg ref={svgRef} className={className} xmlns="http://www.w3.org/2000/svg" viewBox={`${-padding} ${-padding} ${extent} ${extent}`} width={extent} height={extent} role="img" aria-label={`${puzzle.title}${showSolution ? " solution" : " puzzle"}`} fontFamily={design.fontFamily} style={{display:"block",width:"100%",height:"auto"}}>
    <title>{`${puzzle.title}${puzzle.author ? ` — ${puzzle.author}` : ""}`}</title>
    <rect x={-padding} y={-padding} width={extent} height={extent} fill={design.paper} />
    <CellBackgrounds colors={puzzle.cellColors}/>
    {Object.entries(initial.colors || {}).map(([ref,color])=>{ const p=pointForCell(ref);return <rect key={ref} x={p.x-50} y={p.y-50} width="100" height="100" fill={color} />; })}
    <ArtworkLayer puzzle={puzzle} layer="underlay" />
    <GridLines design={design} />
    <ArtworkLayer puzzle={puzzle} layer="overlay" />
    <g className="printed-digits" fill={design.ink} textAnchor="middle" dominantBaseline="central" fontSize={design.digitSize} fontWeight={design.digitWeight}>
      {Array.from({length:81},(_,i)=> {
        const r=Math.floor(i/9), c=i%9, ref=`r${r+1}c${c+1}`, value=digitAt(r,c), p=pointForCell(ref);
        if(value) return <text key={ref} x={p.x} y={p.y}>{value}</text>;
        return <g key={ref} fontSize="22" fontWeight="400">
          {initial.centerNotes?.[ref] && <text x={p.x} y={p.y}>{initial.centerNotes[ref].join("")}</text>}
          {initial.cornerNotes?.[ref]?.map(d=>{const n=Number(d)-1;return <text key={d} x={p.x-32+(n%3)*32} y={p.y-32+Math.floor(n/3)*32}>{d}</text>;})}
        </g>;
      })}
    </g>
    <ArtworkLayer puzzle={puzzle} layer="foreground" />
    {!showSolution && puzzle.fog?.map(fog=><g key={fog.id} fill={fog.color || "#56615d"} opacity={fog.opacity ?? 0.78}>{fog.cells.filter(ref=>{const p=pointForCell(ref), r=(p.y-50)/100, c=(p.x-50)/100;return !revealed.some(([rr,cc])=>Math.max(Math.abs(r-rr),Math.abs(c-cc)) <= (fog.revealRadius ?? 1));}).map(ref=>{const p=pointForCell(ref);return <rect key={ref} x={p.x-49} y={p.y-49} width="98" height="98" />;})}</g>)}
    {onCellPointerDown&&<g data-editor-selection style={{touchAction:"none"}}>{Array.from({length:81},(_,i)=>{
      const ref=`r${Math.floor(i/9)+1}c${i%9+1}`,p=pointForCell(ref),selected=selectedCells.includes(ref);
      return <rect key={ref} x={p.x-48} y={p.y-48} width="96" height="96" fill="transparent" stroke={selected?"#275e55":"none"} strokeWidth="5" role="button" tabIndex="0" aria-label={`Select ${ref}`} aria-pressed={selected}
        onPointerDown={e=>onCellPointerDown(ref,e)} onPointerEnter={e=>onCellPointerEnter?.(ref,e)}
        onKeyDown={e=>{if(e.key===' '||e.key==='Enter'){e.preventDefault();onCellPointerDown(ref,e);}}}/>;
    })}</g>}
  </svg>;
}
