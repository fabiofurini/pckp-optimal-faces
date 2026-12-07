// The running example of the paper: drawing (home page figure) and the playground of explore.html.
'use strict';
const PAL = [['#992d43', '#f4e7e9'], ['#416b91', '#e6edf4'], ['#3a6651', '#eaf0e9'], ['#b5862f', '#f6eedd'],
             ['#6b4c8a', '#eee8f3'], ['#2f7d7a', '#e3f1f0'], ['#8a5a3c', '#f1e9e2'], ['#5b6b2f', '#eef0e2']];
const SVGNS = 'http://www.w3.org/2000/svg';
function el(tag, attrs, parent){
  const e = document.createElementNS(SVGNS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(e);
  return e;
}
const fr = q => q.toString().replace('-', '−');

// Draws the instance with its macroitems; with res.x, each node is filled up to x_i.
// Options: id (unique per figure), height, showX; fill(i) -> fraction in [0,1] (instead of res.x); label(i) -> text shown
// inside the node instead of "p | w"; tag(i) -> text under the node; ring(i) -> true for a dark ring;
// arcLabel(i, j) -> text on the arc; arcClass(i, j) -> 'lc' (dashed grey) or '' .
function drawExample(svg, inst, res, opt = {}){
  svg.replaceChildren();
  const W = 560, H = opt.height || 470, R = 27, pad = 46;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  const xs = inst.pos.map(p => p[0]), ys = inst.pos.map(p => p[1]);
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const sc = Math.min((W - 2 * pad) / (x1 - x0), (H - 2 * pad - 30) / (y1 - y0));
  const X = i => pad + (inst.pos[i][0] - x0) * sc + (W - 2 * pad - (x1 - x0) * sc) / 2;
  const Y = i => pad + 10 + (y1 - inst.pos[i][1]) * sc;
  const defs = el('defs', {}, svg);
  const mk = el('marker', {id: 'ah' + (opt.id || ''), viewBox: '0 0 10 10', refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: 'auto-start-reverse'}, defs);
  el('path', {d: 'M0,0 L10,5 L0,10 z', fill: '#6d6a5e'}, mk);
  const labels = [];
  for (const [i, j] of inst.arcs) {
    const dx = X(j) - X(i), dy = Y(j) - Y(i), L = Math.hypot(dx, dy), ux = dx / L, uy = dy / L;
    const cls = opt.arcClass ? opt.arcClass(i, j) : '';
    el('line', {class: 'arc' + (cls ? ' ' + cls : ''), x1: X(i) + ux * (R + 2), y1: Y(i) + uy * (R + 2), x2: X(j) - ux * (R + 4), y2: Y(j) - uy * (R + 4),
                'marker-end': `url(#ah${opt.id || ''})`}, svg);
    const t = opt.arcLabel && opt.arcLabel(i, j);
    if (t) labels.push([(X(i) + X(j)) / 2, (Y(i) + Y(j)) / 2, t]);
  }
  inst.p.forEach((_, i) => {
    const r = res.rOf[i], [stroke, soft] = PAL[r % PAL.length];
    const g = el('g', {class: 'item'}, svg);
    const fx = opt.fill ? opt.fill(i) : res.x ? res.x[i].val : null;
    if (opt.ring && opt.ring(i)) el('circle', {cx: X(i), cy: Y(i), r: R + 5, fill: 'none', stroke: 'var(--ink)', 'stroke-width': 2.2}, g);
    el('circle', {cx: X(i), cy: Y(i), r: R, fill: fx !== null ? '#fffefa' : soft, stroke, 'stroke-width': 2}, g);
    if (fx !== null && fx > 0) {
      const f = fx, cid = `cl${opt.id || ''}${i}`;
      const cp = el('clipPath', {id: cid}, defs); el('circle', {cx: X(i), cy: Y(i), r: R - 1}, cp);
      el('rect', {x: X(i) - R, y: Y(i) + R - 2 * R * f, width: 2 * R, height: 2 * R * f, fill: soft, 'clip-path': `url(#${cid})`}, g);
      el('circle', {cx: X(i), cy: Y(i), r: R, fill: 'none', stroke, 'stroke-width': 2}, g);
    }
    if (opt.label) {
      const tl = el('text', {class: 'pw', x: X(i), y: Y(i) + 5}, g); tl.textContent = opt.label(i);
    } else {
      el('line', {x1: X(i), y1: Y(i) - 13, x2: X(i), y2: Y(i) + 13, stroke: '#9b978a', 'stroke-width': 1}, g);
      const tp = el('text', {class: 'pw', x: X(i) - 12, y: Y(i) + 5}, g); tp.textContent = String(inst.p[i]).replace('-', '−');
      const tw = el('text', {class: 'pw', x: X(i) + 12, y: Y(i) + 5}, g); tw.textContent = inst.w[i];
    }
    const ti = el('text', {class: 'idx', x: X(i) + R + 9, y: Y(i) - R + 6}, g); ti.textContent = i + 1;
    const tg = opt.tag ? opt.tag(i) : res.x && opt.showX ? 'x = ' + fr(res.x[i]) : '';
    if (tg) { const tx = el('text', {class: 'xv', x: X(i), y: Y(i) + R + 17}, g); tx.textContent = tg; }
  });
  for (const [x, y, t] of labels) { const tl = el('text', {class: 'arclab', x, y: y + 4}, svg); tl.textContent = t; }
}

// Value function z(c) of the LP (concave, piecewise linear) and of the integer problem (a staircase).
function drawValue(svg, inst, res, cap){
  svg.replaceChildren();
  const W = 560, H = 230, L = 46, Rm = 14, T = 14, B = 34;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  const cmax = res.W[res.k], zmax = Math.max(1, res.P[res.q]);
  const zmin = 0;
  const sx = c => L + (W - L - Rm) * c / cmax, sy = z => H - B - (H - B - T) * (z - zmin) / (zmax - zmin);
  el('line', {x1: L, y1: sy(0), x2: W - Rm, y2: sy(0), stroke: '#cfcbbf'}, svg);
  el('line', {x1: L, y1: T, x2: L, y2: H - B, stroke: '#cfcbbf'}, svg);
  for (let r = 0; r <= res.k; r++) {
    const t = el('text', {x: sx(res.W[r]), y: H - B + 16, 'text-anchor': 'middle', 'font-size': 11, fill: '#686d65'}, svg); t.textContent = res.W[r];
  }
  for (let r = 0; r <= res.q; r++) {
    const t = el('text', {x: L - 6, y: sy(res.P[r]) + 4, 'text-anchor': 'end', 'font-size': 11, fill: '#686d65'}, svg); t.textContent = res.P[r];
  }
  const lab = el('text', {x: W - Rm, y: H - 4, 'text-anchor': 'end', 'font-size': 11, fill: '#686d65'}, svg); lab.textContent = 'capacity c';
  // integer optimum, on a fine grid
  let d = '', last = null;
  for (let c = 0; c <= cmax + 1e-9; c += cmax / 400) {
    let z = -Infinity;
    for (const C of res.closed) { let ww = 0, pp = 0; for (let i = 0; i < res.n; i++) if (C >> i & 1) { ww += inst.w[i]; pp += inst.p[i]; } if (ww <= c + 1e-12 && pp > z) z = pp; }
    d += (last === null ? 'M' : (z !== last ? `L${sx(c)},${sy(last)} L` : 'L')) + `${sx(c)},${sy(z)} `; last = z;
  }
  el('path', {d, fill: 'none', stroke: '#9b978a', 'stroke-width': 1.6, 'stroke-dasharray': '4 3'}, svg);
  let lp = `M${sx(0)},${sy(0)} `;
  for (let r = 1; r <= res.q; r++) lp += `L${sx(res.W[r])},${sy(res.P[r])} `;
  lp += `L${sx(cmax)},${sy(res.P[res.q])}`;
  el('path', {d: lp, fill: 'none', stroke: '#992d43', 'stroke-width': 2.4}, svg);
  for (let r = 1; r <= res.q; r++) el('circle', {cx: sx(res.W[r]), cy: sy(res.P[r]), r: 3.5, fill: '#992d43'}, svg);
  el('line', {x1: sx(cap.val), y1: T, x2: sx(cap.val), y2: H - B, stroke: '#416b91', 'stroke-dasharray': '3 3'}, svg);
  el('circle', {cx: sx(cap.val), cy: sy(res.z.val), r: 6, fill: '#fffefa', stroke: '#416b91', 'stroke-width': 2.4}, svg);
}

// ---------------- playground ----------------
function playground(){
  const root = document.getElementById('play'); if (!root) return;
  const base = D.example;
  const PRESETS = [
    {name: 'Running example', p: base.p, w: base.w, arcs: base.arcs, pos: base.pos, cap: 4},
    {name: 'Three tied items', p: [4, 4, 2], w: [4, 4, 2], arcs: [], pos: [[0, 0], [3, -2], [6, 0]], cap: 7},
    {name: 'Two classes', p: [0, 2, 0, 2], w: [1, 1, 1, 1], arcs: [[1, 0], [2, 1], [3, 2]], pos: [[0, 0], [2, -2.5], [4, 0], [6, -2.5]], cap: 3},
  ];
  let cur = 0;
  const inst = {p: base.p.slice(), w: base.w.slice(), arcs: base.arcs, pos: base.pos};
  const $ = id => document.getElementById(id);
  const capR = $('cap'), lbR = $('lb');
  let lbTouched = false;
  function editor(){
    const box = $('edit'); box.innerHTML = '<b>item</b><b>profit p</b><b>weight w</b>';
    inst.p.forEach((_, i) => {
      const s = document.createElement('span'); s.textContent = i + 1; box.appendChild(s);
      for (const [key, min] of [['p', -20], ['w', 1]]) {
        const inp = document.createElement('input'); inp.type = 'number'; inp.min = min; inp.max = 20; inp.step = 1; inp.value = inst[key][i];
        inp.setAttribute('aria-label', `${key === 'p' ? 'profit' : 'weight'} of item ${i + 1}`);
        inp.addEventListener('change', () => {
          let v = Math.round(Number(inp.value)); if (!Number.isFinite(v)) v = inst[key][i];
          v = Math.max(min, Math.min(20, v)); inp.value = v; inst[key][i] = v; lbTouched = false; update(true);
        });
        box.appendChild(inp);
      }
    });
  }
  function update(rescale){
    const tot = inst.w.reduce((a, b) => a + b, 0);
    if (rescale) { capR.max = tot; if (Number(capR.value) > tot) capR.value = tot; }
    const cap = new Q(Math.round(Number(capR.value) * 4), 4);
    const res = analyse(inst, cap);
    $('cap-v').textContent = fr(cap);
    // LB is the value of a feasible integer solution: the slider runs over these values
    const vals = res.feasVals;
    lbR.min = 0; lbR.step = 1; lbR.max = vals.length - 1;
    if (!lbTouched || Number(lbR.value) > vals.length - 1) lbR.value = vals.length - 1;
    const LB = new Q(Math.round(vals[Number(lbR.value)] * 4), 4);
    $('lb-v').textContent = fr(LB) + (LB.cmp(res.zip) === 0 ? ' (the integer optimum)' : '');
    drawExample($('ex-graph'), inst, res, {showX: true, id: 'p'});
    drawValue($('ex-value'), inst, res, cap);
    // macroitems
    $('ex-macro').innerHTML = res.macro.map((m, r) => {
      const [s, f] = PAL[r % PAL.length];
      return `<span class="chip"><i style="background:${f};border-color:${s}"></i>I<sub>${r + 1}</sub> = {${m.items.map(i => i + 1).join(', ')}} · ratio ${m.ratio.html()}</span>`;
    }).join('');
    // summary
    const gap = res.z.sub(res.zip);
    $('z-lp').innerHTML = res.z.html(); $('z-ip').textContent = res.zip; $('z-gap').innerHTML = gap.html();
    let msg;
    if (res.slack) msg = 'The capacity is not binding: the LP takes every macroitem of positive ratio, and nothing more is worth taking.';
    else if (res.degenerate) msg = `The capacity is exactly the weight of the first ${res.h - 1} macroitem${res.h > 2 ? 's' : ''}: a breakpoint, where the optimal faces change. Move the slider a little to see them.`;
    else {
      const taken = res.h === 1 ? '' : res.h === 2 ? 'I<sub>1</sub> completely and ' : `I<sub>1</sub>, …, I<sub>${res.h - 1}</sub> completely and `;
      msg = `The LP takes ${taken}a fraction θ = ${res.theta.html()} of the split macroitem I<sub>${res.h}</sub>; the price of capacity is its ratio λ = ${res.lam.html()}.`;
    }
    $('ex-msg').innerHTML = msg;
    $('dimP').textContent = res.degenerate ? '–' : res.dimPrimal;
    $('dimD').textContent = res.degenerate ? '–' : res.dimDual;
    // table
    const thr = res.z.sub(LB);
    let fc = 0, fb = 0;
    $('ex-rows').innerHTML = inst.p.map((_, i) => {
      const reg = res.region ? res.region[i] : '', c = res.canon && res.canon[i], b = res.best && res.best[i];
      const fixC = c && c.cmp(thr) > 0, fixB = b && b.cmp(thr) > 0;
      fc += !!fixC; fb += !!fixB;
      const to = reg === 'Z' ? '0' : '1';
      return `<tr><td>${i + 1}</td><td class="num">${String(inst.p[i]).replace('-', '−')}</td><td class="num">${inst.w[i]}</td>` +
        `<td class="num">${new Q(inst.p[i], inst.w[i]).html()}</td><td>I<sub>${res.rOf[i] + 1}</sub></td>` +
        `<td>${reg ? `<span class="tag ${reg}">${reg}</span>` : ''}</td><td class="num">${res.x[i].html()}</td>` +
        `<td class="num">${c ? c.html() : '–'}</td><td class="num">${b ? b.html() : '–'}</td>` +
        `<td>${fixC ? `<span class="tag fix">x = ${to}</span>` : ''}</td><td>${fixB ? `<span class="tag fix">x = ${to}</span>` : ''}</td></tr>`;
    }).join('');
    $('fixC').textContent = res.degenerate ? '–' : fc; $('fixB').textContent = res.degenerate ? '–' : fb;
    splitPanel(res);
  }
  function splitPanel(res){
    const box = $('split'), n = inst.p.length;
    const S = PCKP.split(inst, res);
    if (!S) { box.innerHTML = '<p>At this capacity no macroitem is split (a corner of the value curve, or a capacity that does not bind): move the capacity.</p>'; return; }
    const set = m => '{' + PCKP.bitsOf(m, n).map(i => i + 1).join(', ') + '}';
    const ok = v => v ? '<span class="tag" style="color:var(--green)">✓</span>' : '<b style="color:var(--red)">✗</b>';
    const Hn = PCKP.bitsOf(res.Hm, n);
    const rows = S.info.map((K, a) => `<tr><td>K<sub>${a + 1}</sub> = ${set(K.mask)}</td><td class="num">${set(K.down)} · ${K.wDown}</td><td class="num">${set(res.Hm & ~K.up)} · ${K.wNotUp}</td><td>${K.critical ? '<b>critical</b>' : ''}</td></tr>`).join('');
    const br = S.branches.map(B => `<tr><td>${B.t + 1}</td><td>K<sub>${B.cls + 1}</sub></td><td class="num">${B.z1 ? B.z1.html() : 'infeasible'}</td><td class="num">${B.z0 ? B.z0.html() : 'infeasible'}</td><td>${B.decreases ? 'yes' : 'no'}</td><td>${ok(B.ok)}</td></tr>`).join('');
    const fl = S.flow.arcs.length ? S.flow.arcs.map(([i, j], k) => `α<sub>${i + 1},${j + 1}</sub> = ${S.flow.alpha[k].html()}`).join(', ') : 'no arc inside H';
    box.innerHTML =
      `<p>Split macroitem H = I<sub>${res.h}</sub> = ${set(res.Hm)}, price λ<sub>h</sub> = ${res.lam.html()}, capacity left for it c′ = c − w(F) = ${S.cp.html()}. ` +
      `Its inseparability classes (items that every tight subset of H takes together or leaves together): k<sub>0</sub> = ${res.k0}, so the primal face has dimension ${res.dimPrimal}. ` +
      `A class K is <em>critical</em> when w(H \\ ↑K) &lt; c′ &lt; w(↓K), where ↓K is the smallest tight subset containing K and ↑K the classes whose ↓ contains K: ${S.critical >= 0 ? 'here K<sub>' + (S.critical + 1) + '</sub>' : 'here none, so no branching on a single item of H lowers the bound'}.</p>` +
      `<div class="scroll"><table class="data" style="font-size:13.5px"><thead><tr><th>Class</th><th class="num">↓K · weight</th><th class="num">H \\ ↑K · weight</th><th></th></tr></thead><tbody>${rows}</tbody></table></div>` +
      `<p>Branching on each item t of H, both children solved again (exactly, by enumeration of the closures): the bound decreases exactly for the items of the critical class.</p>` +
      `<div class="scroll"><table class="data" style="font-size:13.5px"><thead><tr><th>t</th><th>class</th><th class="num">z with x<sub>t</sub> = 1</th><th class="num">z with x<sub>t</sub> = 0</th><th>below z(c) = ${res.z.html()}?</th><th>as predicted</th></tr></thead><tbody>${br}</tbody></table></div>` +
      `<p>One dual optimum, computed by augmenting paths: ${fl}. The strongly connected components of its residual graph on H (precedence arcs, plus the reverse of each arc with positive flow) are ${S.scc.map(set).join(', ')} ${ok(S.lemma6)} the classes. ` +
      `Arcs between classes, carrying no flow in any dual optimum: ${res.E0.length ? res.E0.map(([i, j]) => `(${i + 1},${j + 1})`).join(', ') : 'none'}. ` +
      `Dimension of the dual face: ${res.AF} + ${res.AZ} + ${res.AH.length - res.E0.length} − ${Hn.length} + ${res.k0} = ${S.dualViaClasses}.</p>`;
  }
  capR.addEventListener('input', () => { lbTouched = false; update(); });
  lbR.addEventListener('input', () => { lbTouched = true; update(); });
  function load(k){
    const P = PRESETS[cur = k];
    Object.assign(inst, {p: P.p.slice(), w: P.w.slice(), arcs: P.arcs, pos: P.pos});
    capR.max = inst.w.reduce((a, c) => a + c, 0); capR.value = P.cap; lbTouched = false;
    $('presets').querySelectorAll('button').forEach((bt, j) => bt.setAttribute('aria-pressed', String(j === k)));
    editor(); update(true);
  }
  $('presets').innerHTML = PRESETS.map((P, k) => `<button class="btn-sm" type="button" aria-pressed="${k === 0}">${P.name}</button>`).join('');
  $('presets').querySelectorAll('button').forEach((bt, k) => bt.addEventListener('click', () => load(k)));
  $('reset').addEventListener('click', () => load(0));
  const want = PRESETS.findIndex(P => location.hash === '#' + P.name.toLowerCase().replace(/ /g, '-'));
  load(want > 0 ? want : 0);
  if (want > 0) { $('split-details').open = true; document.getElementById('play-section').scrollIntoView(); }
}
document.addEventListener('DOMContentLoaded', () => {
  const hero = document.getElementById('hero-graph');
  if (hero && D.example) drawExample(hero, D.example, analyse(D.example, new Q(4)), {id: 'h'});
  playground();
});
