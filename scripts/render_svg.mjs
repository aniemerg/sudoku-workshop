#!/usr/bin/env node
// Write the shared renderer's SVG for one or more design files.
//
//   node scripts/render_svg.mjs designs/foo.json [more.json ...] [--out work/render]
//
// The SVG is exactly what the gallery shows. Open it in a browser to look at it.
// Some converters (rsvg-convert, for one) ignore paint-order and draw cage totals
// and V/X marks as white blobs; judge the picture in a browser, not in those.
import {mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {previewSvg} from '../web/render.js';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2), at = args.indexOf('--out');
const out = at === -1 ? path.join(root, 'work', 'render') : path.resolve(args[at + 1]);
const files = args.filter((a, i) => at === -1 || (i !== at && i !== at + 1));
if (!files.length) { console.error('usage: node scripts/render_svg.mjs designs/foo.json [--out DIR]'); process.exit(1); }
mkdirSync(out, {recursive: true});
for (const file of files) {
  const puzzle = JSON.parse(readFileSync(file, 'utf8'));
  const svg = previewSvg(puzzle).replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" width="720" height="720" font-family="ui-sans-serif, Arial, sans-serif" ');
  const target = path.join(out, `${puzzle.id}.svg`);
  writeFileSync(target, svg);
  console.log(target);
}
