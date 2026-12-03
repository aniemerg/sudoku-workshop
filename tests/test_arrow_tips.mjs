import test from 'node:test';
import assert from 'node:assert/strict';
import {sharedArrowEnds, insetSharedArrowTip} from '../web/arrow-tips.js';

const freezePath = points => Object.freeze(points.map(point => Object.freeze({...point})));
const close = (actual, expected) => assert.ok(Math.abs(actual - expected) < 1e-9,
  `Expected ${actual} to be within rounding error of ${expected}`);

test('opposing shared heads separate inside their original endpoint cell without changing source paths', () => {
  const down = freezePath([{x:250,y:150},{x:250,y:250}]);
  const up = freezePath([{x:250,y:350},{x:250,y:250}]);
  const shared = sharedArrowEnds([down, up]);
  assert.deepEqual([...shared], ['250,250']);
  const a = insetSharedArrowTip(down, shared), b = insetSharedArrowTip(up, shared);
  assert.notEqual(a, down);
  assert.notEqual(b, up);
  assert.deepEqual(a.at(-1), {x:250,y:232});
  assert.deepEqual(b.at(-1), {x:250,y:268});
  assert.ok(a.at(-1).y > 200 && b.at(-1).y < 300);
  assert.deepEqual(down.at(-1), {x:250,y:250});
  assert.deepEqual(up.at(-1), {x:250,y:250});
  assert.deepEqual(a.slice(0,-1), down.slice(0,-1));
});

test('a single head and a crossing at an intermediate point keep their original paths', () => {
  const horizontal = freezePath([{x:0,y:100},{x:100,y:100},{x:200,y:100}]);
  const vertical = freezePath([{x:100,y:0},{x:100,y:100}]);
  const shared = sharedArrowEnds([horizontal, vertical]);
  assert.equal(shared.size, 0);
  assert.equal(insetSharedArrowTip(horizontal, shared), horizontal);
  assert.equal(insetSharedArrowTip(vertical, shared), vertical);
});

test('diagonal pullback has the same physical length as an orthogonal pullback and scales with the board', () => {
  const a = freezePath([{x:0,y:0},{x:100,y:100}]);
  const b = freezePath([{x:200,y:200},{x:100,y:100}]);
  const shared = sharedArrowEnds([a,b]);
  const tip = insetSharedArrowTip(a, shared).at(-1);
  close(Math.hypot(100-tip.x,100-tip.y), 18);
  close(tip.x,tip.y);
  const smallTip = insetSharedArrowTip(a, shared, 50).at(-1);
  close(Math.hypot(100-smallTip.x,100-smallTip.y), 9);
});

test('a very short final segment retains a forward-pointing shaft', () => {
  const a = freezePath([{x:0,y:0},{x:3,y:4}]);
  const b = freezePath([{x:6,y:8},{x:3,y:4}]);
  const tip = insetSharedArrowTip(a, sharedArrowEnds([a,b])).at(-1);
  close(tip.x,1.8);
  close(tip.y,2.4);
  close(Math.hypot(3-tip.x,4-tip.y),2);
});

test('missing and degenerate paths are safe and do not acquire an artificial direction', () => {
  const shared = new Set(['10,20']);
  for (const path of [undefined, [], freezePath([{x:10,y:20}]),
    freezePath([{x:10,y:20},{x:10,y:20}])]) {
    assert.equal(insetSharedArrowTip(path, shared), path);
  }
  assert.doesNotThrow(() => sharedArrowEnds([undefined, [], [{x:10,y:20}]]));
});

test('duplicate trailing vertices cannot make a shortened shaft overshoot its head', () => {
  const a = freezePath([{x:0,y:0},{x:100,y:0},{x:100,y:0}]);
  const b = freezePath([{x:200,y:0},{x:100,y:0}]);
  const result = insetSharedArrowTip(a, sharedArrowEnds([a,b]));
  assert.deepEqual(result, [{x:0,y:0},{x:82,y:0}]);
  assert.equal(a.length,3);
  assert.deepEqual(a.at(-1), {x:100,y:0});
});
