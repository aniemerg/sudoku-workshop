// The renderer and the player adapter accept every design, and the renderer's
// output for the example designs has not changed.
//
//   node --test tests/*.mjs
//
// If you change how something is drawn ON PURPOSE, look at the result in a
// browser, then refresh the snapshots:
//   UPDATE_RENDER_SNAPSHOTS=1 node --test tests/test_render.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync, readdirSync, writeFileSync} from 'node:fs';
import {previewSvg} from '../web/render.js';
import {toLegacy, semanticKey} from '../player/src/lab-adapter.mjs';
import {EXTENDED_TYPES} from '../web/variant-art.js';

const designs = readdirSync(new URL('../designs/', import.meta.url)).filter(f => f.endsWith('.json')).sort()
  .map(f => JSON.parse(readFileSync(new URL('../designs/' + f, import.meta.url), 'utf8')));
const snapshotUrl = new URL('./render-snapshots.json', import.meta.url);
const sha = text => createHash('sha256').update(text).digest('hex');

test('every design renders and reaches the player without carrying an answer', () => {
  assert.ok(designs.length >= 1);
  for (const p of designs) {
    const svg = previewSvg(p);
    assert.match(svg, /^<svg viewBox="-10 -10 470 470"/, p.id);
    assert.ok(svg.endsWith('</svg>'), p.id);
    const art = toLegacy(p);
    assert.equal(art.id, p.id);
    assert.equal(art.solution, undefined, p.id);
    assert.equal(art.initialState, undefined, p.id);
  }
});

test('colour is appearance only: it changes the picture, never the puzzle identity', () => {
  const p = designs[0], recoloured = structuredClone(p), id = p.constraints[0].id;
  recoloured.appearance = {...(p.appearance || {}), byClue: {...(p.appearance?.byClue || {}), [id]: {color: '#123456'}}};
  assert.equal(semanticKey(recoloured), semanticKey(p));
  assert.notEqual(previewSvg(recoloured), previewSvg(p));
  const changed = structuredClone(p); changed.constraints = changed.constraints.slice(1);
  assert.notEqual(semanticKey(changed), semanticKey(p));
});

test('an unknown clue type fails closed in the player adapter', () => {
  const p = structuredClone(designs[0]);
  p.constraints.push({id: 'mystery', type: 'anti-knight', cells: ['r1c1']});
  assert.throws(() => toLegacy(p));
});

test('the renderer knows the newer line types', () => {
  for (const type of ['between', 'entropic', 'region-sum', 'nabner', 'modular', 'zipper', 'xv', 'quadruple', 'diagonal'])
    assert.ok(EXTENDED_TYPES.includes(type), type);
});

test('renderer output for the example designs is unchanged', () => {
  const now = Object.fromEntries(designs.map(p => [p.id, sha(previewSvg(p))]));
  if (process.env.UPDATE_RENDER_SNAPSHOTS) { writeFileSync(snapshotUrl, JSON.stringify(now, null, 1) + '\n'); return; }
  const saved = JSON.parse(readFileSync(snapshotUrl, 'utf8'));
  for (const [id, digest] of Object.entries(saved))
    if (id in now) assert.equal(now[id], digest, `${id}: the rendered SVG changed. Look at it, then refresh the snapshot if intended.`);
});
