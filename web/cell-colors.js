// Authored decoration only. These fills never encode a Sudoku rule or solve mark.
const CELL = /^r[1-9]c[1-9]$/;
const HEX = /^#[0-9a-f]{6}$/i;

export function cellColorEntries(colors = {}) {
  if (!colors || typeof colors !== 'object' || Array.isArray(colors))
    throw new Error('Cell colors must map cell references to six-digit hex colors.');
  const entries = Object.entries(colors);
  for (const [cell, color] of entries) {
    if (!CELL.test(cell) || typeof color !== 'string' || !HEX.test(color))
      throw new Error('Each cell color needs r1c1–r9c9 and a six-digit hex color.');
  }
  return entries;
}

export function paintCellColors(colors, cells, color) {
  const next = Object.fromEntries(cellColorEntries(colors));
  if (!Array.isArray(cells) || cells.some(cell => typeof cell !== 'string' || !CELL.test(cell)))
    throw new Error('Select valid cells to paint.');
  if (color !== null && (typeof color !== 'string' || !HEX.test(color)))
    throw new Error('Choose a six-digit hex cell color.');
  for (const cell of cells) {
    if (color === null) delete next[cell];
    else next[cell] = color;
  }
  return next;
}

export function cellColorsSvg(colors, {point, cellSize = 50}) {
  return cellColorEntries(colors).map(([cell, color]) => {
    const [x, y] = point(cell);
    return `<rect data-cell-color="${cell}" x="${x-cellSize/2}" y="${y-cellSize/2}" width="${cellSize}" height="${cellSize}" fill="${color}"/>`;
  }).join('');
}
