// Mine viewer: one MineLib mine, its macroitems and its plans at the five capacities of the campaign.
'use strict';
(() => {
  const $ = id => document.getElementById(id);
  const mines = (D.mines || []).slice().sort((a, b) => a.n - b.n);
  const params = new URLSearchParams(location.search);
  const state = {name: params.get('mine') || 'zuck_small', ci: Math.max(0, [0.05, 0.1, 0.25, 0.5, 0.75].indexOf(Number(params.get('alpha') || 0.25))),
                 plan: params.get('plan') === 'ip' ? 'ip' : 'lp', view: params.get('view') === 'section' ? 'section' : '3d', colour: 'macro', rot: 0, axis: 'y', slice: null};
  let mine = null, B = null;                                 // B: decoded block data

  const sel = $('mine');
  for (const m of mines) { const o = document.createElement('option'); o.value = m.name; o.textContent = `${NAME(m.name)} · ${fmt(m.n)} blocks`; sel.appendChild(o); }
  if (!mines.some(m => m.name === state.name)) state.name = mines[0].name;
  sel.value = state.name;
  sel.addEventListener('change', () => load(sel.value));

  function load(name){
    state.name = name; state.slice = null;
    history.replaceState(null, '', `?mine=${encodeURIComponent(name)}&alpha=${[0.05, 0.1, 0.25, 0.5, 0.75][state.ci]}`);
    $('status').className = 'status wait'; $('status').textContent = 'Loading the blocks of the mine…';
    const done = () => { mine = window.PCKP_MINES[name]; decode(); render(true); };
    if (window.PCKP_MINES && window.PCKP_MINES[name]) return done();
    const s = document.createElement('script'); s.src = `data/mines/${name}.js`; s.onload = done;
    s.onerror = () => { $('status').className = 'status bad'; $('status').textContent = 'The data of this mine could not be loaded.'; };
    document.head.appendChild(s);
  }
  function decode(){
    const n = mine.n, raw = b64bytes(mine.blocks), nb = Math.ceil(n / 8);
    const r = new Uint16Array(n);
    for (let i = 0; i < n; i++) r[i] = raw[3 * n + 2 * i] | raw[3 * n + 2 * i + 1] << 8;
    const sols = mine.cases.map((_, c) => raw.subarray(5 * n + c * nb, 5 * n + (c + 1) * nb));
    const [X, Y, Z] = mine.dims, col = new Int32Array(n);
    const x = raw.subarray(0, n), y = raw.subarray(n, 2 * n), z = raw.subarray(2 * n, 3 * n);
    for (let i = 0; i < n; i++) col[i] = y[i] * X + x[i];
    const top = new Uint8Array(X * Y), bottom = new Uint8Array(X * Y).fill(255);
    for (let i = 0; i < n; i++) { const c = col[i]; if (z[i] + 1 > top[c]) top[c] = z[i] + 1; if (z[i] < bottom[c]) bottom[c] = z[i]; }
    const grid = new Int32Array(X * Y * Z).fill(-1);       // block index at (x, y, z)
    for (let i = 0; i < n; i++) grid[(z[i] * Y + y[i]) * X + x[i]] = i;
    const ratio = mine.macro.map(([w, p]) => p / w);
    B = {n, x, y, z, r, sols, X, Y, Z, col, top, bottom, grid, ratio};
  }
  // the selected plan: 1 = dug, 2 = split macroitem (LP only), 0 = not dug
  function plan(){
    const c = mine.cases[state.ci], n = B.n, s = new Uint8Array(n);
    if (state.plan === 'lp') { for (let i = 0; i < n; i++) s[i] = B.r[i] < c.h - 1 ? 1 : B.r[i] === c.h - 1 ? 2 : 0; }
    else { const b = B.sols[state.ci]; for (let i = 0; i < n; i++) s[i] = b[i >> 3] >> (7 - (i & 7)) & 1; }
    return s;
  }
  const rgb = c => `rgb(${c[0]},${c[1]},${c[2]})`;
  const mix = (c, f, to = [250, 248, 244]) => c.map((v, j) => Math.round(v * f + to[j] * (1 - f)));

  function render(first){
    if (!mine) return;
    const c = mine.cases[state.ci], S = plan();
    document.querySelectorAll('#alphas button').forEach((b, i) => b.setAttribute('aria-pressed', i === state.ci));
    document.querySelectorAll('[data-plan]').forEach(b => b.setAttribute('aria-pressed', b.dataset.plan === state.plan));
    document.querySelectorAll('[data-view]').forEach(b => b.setAttribute('aria-pressed', b.dataset.view === state.view));
    document.querySelectorAll('[data-colour]').forEach(b => b.setAttribute('aria-pressed', b.dataset.colour === state.colour));
    $('rot-box').hidden = state.view !== '3d';
    $('legend').innerHTML = state.view === '3d'
      ? '<span class="chip"><i style="background:#783a34;border-color:#783a34"></i>dug to the bottom</span><span class="chip"><i style="background:#5680b0;border-color:#5680b0"></i>split macroitem</span>'
      : '<span class="chip">full colour: dug · faded: left in the ground</span><span class="chip"><i style="background:#5680b0;border-color:#5680b0"></i>split macroitem</span>'; $('slice-box').hidden = state.view !== 'section'; $('colour-box').hidden = state.view !== '3d';
    if (state.view === '3d') draw3d(S); else drawSection(S, first);
    // panel
    const lp = state.plan === 'lp', dug = lp ? c.inLP : c.dug;
    $('status').className = 'status';
    $('status').innerHTML = lp
      ? `Best fractional plan: macroitems I<sub>1</sub>…I<sub>${c.h - 1}</sub> dug completely, and a fraction θ = ${fmt(c.theta, 3)} of the split macroitem I<sub>${c.h}</sub> (in blue).`
      : `Best integer plan found by the experiments: ${fmt(c.dug)} blocks, ${c.proven ? '<strong>proven optimal</strong> by the solver' : 'not proven optimal within the time limit'}. Checked in exact arithmetic: every precedence, the capacity, the value.`;
    $('v-cap').textContent = fmt(Math.round(c.c));
    $('v-zlp').textContent = fmt(Math.round(c.zlp));
    $('v-best').textContent = fmt(Math.round(c.best));
    $('v-best-l').textContent = c.proven ? 'integer optimum (proven)' : 'best integer value found (not proven optimal)';
    $('v-gap-l').textContent = c.proven ? 'gap' : 'gap to the best value found';
    $('v-gap').textContent = fmt(c.gap, c.gap < 0.1 ? 3 : 2) + '%';
    $('v-dug').textContent = fmt(dug);
    $('v-h').textContent = `${fmt(c.h - 1)} + θ`;
    const t = g => c.time[g] !== null ? fmt(c.time[g], 1) + ' s' : (c.partial || {})[g] !== undefined ? fmt(c.partial[g], 1) + (c.solved[g] === 2 ? ' s, the larger of the two seeds solved' : ' s, the only seed solved') : 'not solved';
    const row = (what, g) => `<tr><td>${what}</td><td class="num">${g === 'BASE' ? '–' : fmt(c.fixed[g], 1) + '%'}</td><td class="num">${t(g)}</td></tr>`;
    $('v-runs').innerHTML = row('Gurobi alone', 'BASE') + row('UP', 'UP') + row('KNOWN', 'KNOWN-H') +
      row('canonical', 'RC-H') + row('strongest', 'BEST-H') + row('<b>BESTK</b>', 'BESTK-H');
    $('m-stats').innerHTML = `<div><b>${fmt(mine.n)}</b><span>blocks</span></div><div><b>${fmt(mine.m)}</b><span>precedences</span></div>` +
      `<div><b>${fmt(mine.k)}</b><span>macroitems</span></div><div><b>${fmt(mine.q)}</b><span>of positive value</span></div>`;
    $('m-title').textContent = NAME(mine.name) + '.';
  }

  // ---- 3D: the terrain after digging, as a height map ----
  function draw3d(S){
    const {X, Y, n, col, z, r, top, bottom} = B, q = mine.q;
    const floor = new Uint8Array(X * Y), topBlock = new Int32Array(X * Y).fill(-1);
    for (let i = 0; i < n; i++) if (S[i] !== 1) {
      const c = col[i];
      if (z[i] + 1 > floor[c]) { floor[c] = z[i] + 1; topBlock[c] = i; }
    }
    for (let c = 0; c < X * Y; c++) if (top[c] && topBlock[c] < 0) floor[c] = bottom[c];
    const dugC = [120, 58, 52], split = [86, 128, 176];
    drawHeights($('cv'), X, Y, top, floor, {rot: state.rot, tint: (x, y) => {
      const c = y * X + x, i = topBlock[c];
      if (i < 0) return dugC;
      if (S[i] === 2) return split;
      if (state.colour === 'terrain') return floor[c] < top[c] ? [176, 128, 104] : [226, 214, 186];
      return macroColour(r[i], q);
    }});
  }
  // ---- section: one vertical slice, blocks coloured by macroitem ----
  function drawSection(S, first){
    const {X, Y, Z, grid, r} = B, q = mine.q, along = state.axis === 'y' ? X : Y, depth = state.axis === 'y' ? Y : X;
    const sl = $('slice');
    sl.max = depth - 1;
    if (state.slice === null || first) state.slice = Math.floor(depth / 2);
    sl.value = state.slice; $('slice-v').textContent = `${state.axis === 'y' ? 'y' : 'x'} = ${state.slice}`;
    const cv = $('cv'), dpr = window.devicePixelRatio || 1, W = cv.clientWidth, H = cv.clientHeight;
    cv.width = W * dpr; cv.height = H * dpr;
    const g = cv.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H);
    const sw = (W - 20) / along, sh = Math.min((H - 20) / Z, sw * 3);    // flat mines: vertical scale up to 3x
    const ox = (W - along * sw) / 2, oy = (H - Z * sh) / 2;
    for (let a = 0; a < along; a++) for (let zz = 0; zz < Z; zz++) {
      const x = state.axis === 'y' ? a : state.slice, y = state.axis === 'y' ? state.slice : a;
      const i = grid[(zz * Y + y) * X + x]; if (i < 0) continue;
      const c = macroColour(r[i], q), px = ox + a * sw, py = oy + (Z - 1 - zz) * sh;
      g.fillStyle = rgb(S[i] === 1 ? c : S[i] === 2 ? mix([86, 128, 176], 0.85) : mix(c, 0.28));
      g.fillRect(px, py, sw + 0.5, sh + 0.5);
    }
    cv.onmousemove = e => {
      const rect = cv.getBoundingClientRect(), a = Math.floor((e.clientX - rect.left - ox) / sw), zz = Z - 1 - Math.floor((e.clientY - rect.top - oy) / sh);
      const tip = $('tip');
      if (a < 0 || a >= along || zz < 0 || zz >= Z) { tip.style.display = 'none'; return; }
      const x = state.axis === 'y' ? a : state.slice, y = state.axis === 'y' ? state.slice : a, i = grid[(zz * Y + y) * X + x];
      if (i < 0) { tip.style.display = 'none'; return; }
      tip.textContent = `block ${i} · macroitem ${r[i] + 1} · value per tonne ${fmt(B.ratio[r[i]], 3)}${S[i] === 1 ? ' · dug' : S[i] === 2 ? ' · split' : ''}`;
      tip.style.display = 'block'; tip.style.left = (e.clientX - rect.left + 12) + 'px'; tip.style.top = (e.clientY - rect.top + 12) + 'px';
    };
    cv.onmouseleave = () => { $('tip').style.display = 'none'; };
  }

  // ---- downloads ----
  function save(name, text){
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], {type: 'text/plain'})); a.download = name; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
  const licence = '# MineLib instance (Espinoza, Goycoolea, Moreno, Newman 2013), CC BY-SA 3.0; derived data under the same licence.\n' +
    '# Source: https://fabiofurini.github.io/pckp-optimal-faces/ (Dose, Furini, Locatelli)\n';
  $('dl-sol').addEventListener('click', () => {
    const c = mine.cases[state.ci], b = B.sols[state.ci], ids = [];
    for (let i = 0; i < B.n; i++) if (b[i >> 3] >> (7 - (i & 7)) & 1) ids.push(i);
    save(`${mine.name}_alpha${c.alpha}_solution.txt`,
      `# ${mine.name}, capacity ${c.c} (alpha = ${c.alpha} of the weight of the ultimate pit M_q)\n# value ${c.best}, ${c.proven ? 'proven optimal' : 'best found, not proven optimal'}; ${ids.length} blocks; block numbers as in the MineLib files\n` +
      licence + ids.join('\n') + '\n');
  });
  $('dl-macro').addEventListener('click', () => {
    let s = `# ${mine.name}: canonical sequence of macroitems (certified in exact arithmetic)\n` + licence + 'block,x,y,z,macroitem,ratio\n';
    for (let i = 0; i < B.n; i++) s += `${i},${B.x[i]},${B.y[i]},${B.z[i]},${B.r[i] + 1},${B.ratio[B.r[i]]}\n`;
    save(`${mine.name}_macroitems.csv`, s);
  });

  // ---- controls ----
  $('alphas').innerHTML = [0.05, 0.1, 0.25, 0.5, 0.75].map((a, i) => `<button type="button" data-i="${i}">α = ${a}</button>`).join('');
  $('alphas').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; state.ci = Number(b.dataset.i);
    history.replaceState(null, '', `?mine=${encodeURIComponent(state.name)}&alpha=${[0.05, 0.1, 0.25, 0.5, 0.75][state.ci]}`); render(); });
  document.querySelectorAll('[data-plan]').forEach(b => b.addEventListener('click', () => { state.plan = b.dataset.plan; render(); }));
  document.querySelectorAll('[data-view]').forEach(b => b.addEventListener('click', () => { state.view = b.dataset.view; render(true); }));
  document.querySelectorAll('[data-colour]').forEach(b => b.addEventListener('click', () => { state.colour = b.dataset.colour; render(); }));
  $('rot-l').addEventListener('click', () => { state.rot = (state.rot + 3) % 4; render(); });
  $('rot-r').addEventListener('click', () => { state.rot = (state.rot + 1) % 4; render(); });
  $('slice').addEventListener('input', () => { state.slice = Number($('slice').value); render(); });
  document.querySelectorAll('[data-axis]').forEach(b => b.addEventListener('click', () => { state.axis = b.dataset.axis;
    document.querySelectorAll('[data-axis]').forEach(x => x.setAttribute('aria-pressed', x === b)); state.slice = null; render(true); }));
  let t; window.addEventListener('resize', () => { clearTimeout(t); t = setTimeout(() => render(), 150); });
  load(state.name);
})();
