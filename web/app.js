// Gallery and review page. Artwork comes only from render.js, the same
// renderer every other tool uses, so a puzzle looks the same everywhere.
import {previewSvg} from '/render.js';

const app = document.getElementById('app');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'})[c]);
const RULE_NAMES = {thermo: 'thermometers', whisper: 'whispers', renban: 'renban', killer: 'cages', arrow: 'arrows',
  palindrome: 'palindromes', odd: 'odd circles', even: 'even squares', 'kropki-black': 'black dots', 'kropki-white': 'white dots',
  xv: 'V / X sums', quadruple: 'quadruple circles', diagonal: 'diagonals', between: 'between lines', entropic: 'entropic lines',
  'region-sum': 'region sum lines', nonrepeat: 'cages without totals', nabner: 'Nabner lines', modular: 'modular lines', zipper: 'zipper lines'};
const REQUIREMENTS = [['puzzle', 'Finished puzzle'], ['unique', 'One solution, proved'], ['solution', 'Solution grid'],
  ['renders', 'Renders correctly'], ['solve', 'Recorded blind solve'], ['clean', 'No long trial and error'],
  ['difficulty', 'Difficulty estimate'], ['hints', 'Five reviewed hints']];
const MARK = {yes: '✓', no: '✗', todo: '·', check: '?', draft: '~'};
const json = async path => { const r = await fetch(path, {cache: 'no-store'}); if (!r.ok) throw Error(`${path}: ${r.status}`); return r.json(); };
const givens = p => p.grid.join('').replace(/[^1-9]/g, '').length;
const ruleTypes = p => [...new Set(p.constraints.map(c => c.type))];

function statusLine(status) {
  if (!status) return '<span class="status">Not in the tracker yet</span>';
  const kind = status.playReady ? 'ready' : status.status === 'blocked' ? 'blocked' : '';
  const next = status.lifecycle?.nextActions?.[0]?.action;
  const label = status.playReady ? 'Play ready' : status.setAside ? `Set aside · ${status.setAside.outcome}` : next ? `Next: ${next.replaceAll('-', ' ')}` : status.status;
  return `<span class="status ${kind}">${esc(label)}</span>`;
}
const difficulty = status => status?.difficulty ? `<span class="difficulty" title="Editor's estimate, 1 to 10">${status.difficulty}/10</span>` : '';

function gallery(catalog) {
  const s = catalog.summary;
  document.getElementById('summary').textContent = s ? `${s['play ready']} play ready of ${s.designs} designs` : 'Run scripts/play_ready.py to build the tracker';
  if (!catalog.puzzles.length) { app.innerHTML = '<p class="muted empty">No designs yet. Add one to designs/ and refresh.</p>'; return; }
  app.innerHTML = `<div class="cards">${catalog.puzzles.map(({design: p, status}) => `
    <article class="card${status?.setAside ? ' aside' : ''}">
      <a class="preview" href="/?puzzle=${encodeURIComponent(p.id)}" aria-label="Open ${esc(p.title)}">${previewSvg(p)}</a>
      <div class="card-body">
        <h2>${esc(p.title)}</h2>
        <p>${esc(p.design?.motif || '')}</p>
        <div class="chips">${ruleTypes(p).map(t => `<span>${esc(RULE_NAMES[t] || t)}</span>`).join('')}<span>${givens(p) ? `${givens(p)} given digits` : 'no given digits'}</span></div>
        <div class="card-footer">${statusLine(status)}${difficulty(status)}<a class="button" href="/player/?id=${encodeURIComponent(p.id)}">Play</a></div>
      </div>
    </article>`).join('')}</div>`;
}

// Digits drawn over the puzzle for the solve stepper and the solution toggle.
function digitsSvg(board, fresh = {}) {
  let out = '';
  for (const [cell, d] of Object.entries(board)) {
    const r = Number(cell[1]) - 1, c = Number(cell[3]) - 1, isNew = cell in fresh;
    out += `<text x="${25 + c * 50}" y="${34 + r * 50}" text-anchor="middle" font-family="Arial,sans-serif" font-size="27" fill="${isNew ? '#a5633d' : '#226558'}" stroke="#fffef9" stroke-width="3" paint-order="stroke">${d}</text>`;
  }
  return out;
}
const withDigits = (p, board, fresh) => previewSvg(p).replace(/<\/svg>$/, digitsSvg(board, fresh) + '</svg>');

async function detail(id) {
  let p, review;
  try { [p, review] = await Promise.all([json('/api/puzzle/' + encodeURIComponent(id)), json('/api/review/' + encodeURIComponent(id))]); }
  catch { app.innerHTML = '<a class="back" href="/">← All puzzles</a><p class="muted empty">That puzzle could not be found.</p>'; return; }
  const status = review.status, steps = review.route?.steps || [];
  document.title = `${p.title} · Sudoku Workshop`;
  const notes = status ? Object.entries(status.notes || {}).map(([k, v]) => `${esc(REQUIREMENTS.find(r => r[0] === k)?.[1] || k)}: ${esc(v)}`) : [];
  if (status?.setAside) notes.unshift(`Set aside (${esc(status.setAside.outcome)}${status.setAside.by ? `, replaced by <a href="/?puzzle=${encodeURIComponent(status.setAside.by)}">${esc(status.setAside.by)}</a>` : ''}): ${esc(status.setAside.reason)}`);
  app.innerHTML = `
    <a class="back" href="/">← All puzzles</a>
    <div class="detail">
      <div class="board"><div id="board">${previewSvg(p)}</div><p class="board-caption" id="caption"></p></div>
      <div>
        <div class="detail-head"><h2>${esc(p.title)}</h2>${difficulty(status)}${statusLine(status)}</div>
        <p class="motif">${esc(p.design?.motif || '')}</p>
        <div class="actions"><a class="button" href="/player/?id=${encodeURIComponent(p.id)}">Play</a><a class="button quiet" href="/player/?id=${encodeURIComponent(p.id)}&view=studio">Design studio</a></div>
        <section><h3>Rules</h3><ul class="rules">${p.rules.map(r => `<li>${esc(r)}</li>`).join('')}</ul></section>
        <section><h3>Play-ready checklist</h3>
          ${status ? `<ul class="checklist">${REQUIREMENTS.map(([k, label]) => `<li class="${status.req[k]}"><b>${MARK[status.req[k]]}</b>${label}</li>`).join('')}</ul>` : '<p class="muted">Run <code>python3 scripts/play_ready.py</code> to check this design.</p>'}
          ${notes.length ? `<p class="notes">${notes.join('<br>')}</p>` : ''}
          ${review.route?.difficultyReasons ? `<p class="small"><b>Editor on difficulty:</b> ${esc(review.route.difficultyReasons)}</p>` : ''}
        </section>
        ${review.hints ? `<section><h3>Five opening hints</h3>
          <ol class="hints">${review.hints.items.map(t => `<li class="hidden">${esc(t.replace(/^\d\.\s*/, ''))}</li>`).join('')}</ol>
          <div class="row"><button class="button quiet" id="next-hint">Show the next hint</button><span class="muted" id="hint-note">${review.hints.verdict === 'sound' && review.hints.current ? 'Independently reviewed: sound.' : 'Not yet reviewed for this version of the design.'}</span></div></section>` : ''}
        ${steps.length ? `<section><h3>Recorded solve</h3>
          <div class="stepper"><button id="prev" aria-label="Previous step">←</button><input id="slider" type="range" min="0" max="${steps.length}" value="0" aria-label="Step"><button id="next" aria-label="Next step">→</button></div>
          <div class="step-text" id="step-text"></div>
          <p class="small">Solved blind by ${esc(review.route.solver || 'an agent')} with ${review.route.reveals} revealed digits and ${review.route.wrong} wrong entries, then checked step by step by a separate editor${review.route.editor ? ` (${esc(review.route.editor)})` : ''}. Stepping through it is a spoiler.</p></section>` : ''}
        <section><h3>Solution</h3><div class="row"><button class="button quiet" id="solution">Show the solution</button></div></section>
      </div>
    </div>`;
  const board = document.getElementById('board'), caption = document.getElementById('caption');
  document.getElementById('next-hint')?.addEventListener('click', event => {
    const hidden = app.querySelector('.hints li.hidden');
    hidden?.classList.remove('hidden');
    if (!app.querySelector('.hints li.hidden')) event.target.disabled = true;
  });
  const slider = document.getElementById('slider');
  function showStep(n) {
    const filled = {}, fresh = n ? steps[n - 1].cells : {};
    steps.slice(0, n).forEach(s => Object.assign(filled, s.cells));
    board.innerHTML = n ? withDigits(p, filled, fresh) : previewSvg(p);
    caption.textContent = n ? `Recorded solve, after step ${n} of ${steps.length}. New digits are in copper.` : '';
    const s = steps[n - 1];
    document.getElementById('step-text').innerHTML = !n ? '<small>Start</small>The puzzle as the solver first saw it.'
      : `<small>${s.kind === 'step' ? `Step ${s.n}` : s.kind === 'fill' ? 'Plain fills' : 'Revealed digit'} · ${Object.entries(s.cells).map(([c, d]) => `${c}=${d}`).join(' ')}</small>${esc(s.text.replace(/^Reason:\s*/, ''))}`;
  }
  if (slider) {
    slider.addEventListener('input', () => showStep(Number(slider.value)));
    const move = d => { slider.value = Math.max(0, Math.min(steps.length, Number(slider.value) + d)); showStep(Number(slider.value)); };
    document.getElementById('prev').addEventListener('click', () => move(-1));
    document.getElementById('next').addEventListener('click', () => move(1));
    showStep(0);
  }
  let shown = false;
  document.getElementById('solution').addEventListener('click', async event => {
    shown = !shown;
    if (!shown) { board.innerHTML = previewSvg(p); caption.textContent = ''; event.target.textContent = 'Show the solution'; if (slider) { slider.value = 0; showStep(0); } return; }
    try {
      const s = await json('/api/solution/' + encodeURIComponent(id)), cells = {};
      s.grid.forEach((row, r) => [...row].forEach((d, c) => { if (!/[1-9]/.test(p.grid[r][c])) cells[`r${r + 1}c${c + 1}`] = d; }));
      board.innerHTML = withDigits(p, cells, {}); caption.textContent = 'The solution.'; event.target.textContent = 'Hide the solution';
    } catch { shown = false; caption.textContent = 'No recorded solution yet: this design has no reviewed solve.'; }
  });
}

const id = new URLSearchParams(location.search).get('puzzle');
try {
  const catalog = await json('/api/catalog');
  const s = catalog.summary;
  document.getElementById('summary').textContent = s ? `${s['play ready']} play ready of ${s.designs} designs` : '';
  if (id) await detail(id); else gallery(catalog);
} catch (error) {
  app.innerHTML = `<p class="muted empty">Could not load the catalogue (${esc(error.message)}). Start the server with <code>python3 serve.py</code>.</p>`;
}
