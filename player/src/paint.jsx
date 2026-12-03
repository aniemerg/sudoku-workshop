import React, { useId } from "react";

export const PALETTES = {
  woodland: { name: "Woodland", colors: ["#c5b183", "#8b9a62", "#b68d70", "#d8c59c"] },
  garden: { name: "Garden", colors: ["#cc7899", "#8da85e", "#8babc3", "#b5a1c4"] },
  mineral: { name: "Mineral", colors: ["#809d9a", "#b28d78", "#9b94af", "#d0b777"] },
  pastel: { name: "Pastel cages", colors: ["#e9c4d2", "#d9e2ad", "#dcd4e8", "#f1d4b8"] },
};

// Deterministic vector patches, wrapped at tile edges. No raster assets or filters.
export function camouflagePatches(seed = 1) {
  let state = seed >>> 0;
  const random = () => { state = (Math.imul(state, 1664525) + 1013904223) >>> 0; return state / 4294967296; };
  return Array.from({ length: 15 }, (_, i) => {
    const x = random() * 160, y = random() * 160, radius = 16 + random() * 24;
    const points = Array.from({ length: 8 }, (_, j) => {
      const angle = j * Math.PI / 4, r = radius * (0.65 + random() * 0.7);
      return { x: x + Math.cos(angle) * r * 1.4, y: y + Math.sin(angle) * r * 0.7 };
    });
    const mid = (a, b) => `${((a.x+b.x)/2).toFixed(2)} ${((a.y+b.y)/2).toFixed(2)}`;
    const d = `M ${mid(points.at(-1),points[0])} ` + points.map((p,j)=>`Q ${p.x.toFixed(2)} ${p.y.toFixed(2)} ${mid(p,points[(j+1)%8])}`).join(" ") + " Z";
    return { d, colorIndex: i + 1 };
  });
}

export function PaintDefinition({ id, paint }) {
  if (!paint) return null;
  const { colors, type } = paint, scale = paint.scale ?? 1, angle = paint.angle ?? 0;
  if (type === "gradient") return <linearGradient id={id} gradientUnits="userSpaceOnUse" x1="0" y1="450" x2={900*scale} y2="450" gradientTransform={`rotate(${angle} 450 450)`}>
    {colors.map((color,i)=><stop key={i} offset={`${i/(colors.length-1)*100}%`} stopColor={color}/>)}
  </linearGradient>;
  return <pattern id={id} patternUnits="userSpaceOnUse" width="160" height="160" patternTransform={`rotate(${angle}) scale(${scale})`}>
    <rect width="160" height="160" fill={colors[0]}/>
    {type === "stripes" ? colors.map((color,i)=><rect key={i} x={i*160/colors.length} width={160/colors.length+0.1} height="160" fill={color}/>) :
      camouflagePatches(paint.seed ?? 1).map((patch,i)=><g key={i} fill={colors[1+(patch.colorIndex-1)%(colors.length-1)]}>{[-160,0,160].flatMap(x=>[-160,0,160].map(y=><path key={`${x},${y}`} d={patch.d} transform={`translate(${x} ${y})`}/>))}</g>)}
  </pattern>;
}

export function usePaint(paint, fallback) {
  const id = `paint-${useId().replace(/:/g, "")}`;
  return { color: paint ? `url(#${id})` : fallback, defs: paint ? <defs><PaintDefinition id={id} paint={paint}/></defs> : null };
}
