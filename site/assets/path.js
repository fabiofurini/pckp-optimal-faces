// Example 1 (path.html): the parametric path of the running example.  Everything is computed from the data of the
// instance (D.example) by pckp.js, in exact rational arithmetic.
'use strict';
document.addEventListener('DOMContentLoaded', () => {
  const inst = D.example, n = inst.p.length, $ = id => document.getElementById(id);
  const tot = inst.w.reduce((a, b) => a + b, 0);
  const set = m => '{' + PCKP.bitsOf(m, n).map(i => i + 1).join(', ') + '}';
  const T = q => (q === null ? '–' : q.toString().replace(/-/g, '−'));
  const Hq = q => q.html();
  let mode = 'lam';

  // ---- plot of u(lambda): the affine pieces p(M_r) - lambda w(M_r), their maximum, the current price ----
  function drawU(svg, res, lam, ub){
    svg.replaceChildren();
    const W = 560, Hh = 230, L = 46, Rm = 14, Tp = 14, B = 34, lmax = 3;
    svg.setAttribute('viewBox', `0 0 ${W} ${Hh}`);
    const ylo = -1, yhi = Math.max(1, ...res.P);                       // u(0) = max_r p(M_r); u >= 0 (empty closure)
    const sx = l => L + (W - L - Rm) * l / lmax, sy = u => Hh - B - (Hh - B - Tp) * (u - ylo) / (yhi - ylo);
    el('line', {x1: L, y1: sy(0), x2: W - Rm, y2: sy(0), stroke: '#cfcbbf'}, svg);
    el('line', {x1: L, y1: Tp, x2: L, y2: Hh - B, stroke: '#cfcbbf'}, svg);
    const clipId = 'uclip';
    const cp = el('clipPath', {id: clipId}, el('defs', {}, svg)); el('rect', {x: L, y: Tp, width: W - L - Rm, height: Hh - B - Tp}, cp);
    for (let r = 0; r <= res.k; r++)
      el('line', {x1: sx(0), y1: sy(res.P[r]), x2: sx(lmax), y2: sy(res.P[r] - lmax * res.W[r]), stroke: '#bdb9ad', 'stroke-dasharray': '4 3', 'clip-path': `url(#${clipId})`}, svg);
    // u itself, from the path: breakpoints at the ratios of the macroitems
    const pts = [];
    for (let s = 0; s <= 240; s++) { const l = new Q(s, 80); pts.push([sx(l.val), sy(PCKP.uPath(res, l).val)]); }
    el('path', {d: 'M' + pts.map(p => p.join(',')).join(' L'), fill: 'none', stroke: '#992d43', 'stroke-width': 2.4, 'clip-path': `url(#${clipId})`}, svg);
    for (const m of res.macro) if (m.ratio.cmp(0) >= 0 && m.ratio.val <= lmax) {
      el('circle', {cx: sx(m.ratio.val), cy: sy(PCKP.uPath(res, m.ratio).val), r: 3.5, fill: '#992d43'}, svg);
      const t = el('text', {x: sx(m.ratio.val), y: Hh - B + 16, 'text-anchor': 'middle', 'font-size': 11, fill: '#686d65'}, svg); t.textContent = T(m.ratio);
    }
    for (const v of [0, ...res.P.filter((p, r) => r <= res.q)]) { const t = el('text', {x: L - 6, y: sy(v) + 4, 'text-anchor': 'end', 'font-size': 11, fill: '#686d65'}, svg); t.textContent = v; }
    const lab = el('text', {x: W - Rm, y: Hh - 4, 'text-anchor': 'end', 'font-size': 11, fill: '#686d65'}, svg); lab.textContent = 'price λ';
    el('line', {x1: sx(lam.val), y1: Tp, x2: sx(lam.val), y2: Hh - B, stroke: '#416b91', 'stroke-dasharray': '3 3'}, svg);
    el('circle', {cx: sx(lam.val), cy: sy(ub.val), r: 6, fill: '#fffefa', stroke: '#416b91', 'stroke-width': 2.4}, svg);
  }

  const base = analyse(inst, new Q(4));
  $('ex-macro').innerHTML = base.macro.map((m, r) => {
    const [s, f] = PAL[r % PAL.length];
    return `<span class="chip"><i style="background:${f};border-color:${s}"></i>I<sub>${r + 1}</sub> = ${set(m.mask)} · ratio ${m.ratio.html()}</span>`;
  }).join('');

  function update(){
    const st = $('status');
    $('lam-box').hidden = mode !== 'lam'; $('cap-box').hidden = mode !== 'cap';
    document.querySelectorAll('[data-mode]').forEach(b => b.setAttribute('aria-pressed', b.dataset.mode === mode));
    if (mode === 'lam') {
      const lam = new Q(Number($('lam').value), 8);
      $('lam-v').innerHTML = Hq(lam);
      const {u, Mmax} = PCKP.uBrute(inst, base, lam), up = PCKP.uPath(base, lam);
      // the smallest best closure, from all the closures
      let Mmin = (1 << n) - 1;
      for (const C of base.closed) if (new Q(PCKP.popw(C, inst.p, n)).sub(lam.mul(PCKP.popw(C, inst.w, n))).cmp(u) === 0) Mmin &= C;
      const r = PCKP.prefixAt(base, lam), pref = PCKP.prefixMask(base, r);
      $('k-u').innerHTML = Hq(u); $('k-M').textContent = Mmax ? set(Mmax) : '∅';
      $('fig-title').textContent = 'Inside each item: its value at price λ, p − λ w; filled: the largest best closure';
      drawExample($('ex-graph'), inst, base, {id: 'l', fill: i => (Mmax >> i & 1) ? 1 : 0, label: i => T(new Q(inst.p[i]).sub(lam.mul(inst.w[i])))});
      drawU($('ex-plot'), base, lam, u);
      const atBreak = base.macro.findIndex(m => m.ratio.cmp(lam) === 0);
      let msg = `At λ = ${Hq(lam)} the best closures are worth u(λ) = ${Hq(u)}. The largest of them is ` +
        (r === 0 ? 'the empty set M<sub>0</sub>' : `M<sub>${r}</sub> = I<sub>1</sub>${r > 1 ? ' ∪ … ∪ I<sub>' + r + '</sub>' : ''} = ${set(pref)}`) + '.';
      if (atBreak >= 0) msg += ` This price is the ratio of I<sub>${atBreak + 1}</sub>, a breakpoint: the smallest best closure is ${Mmin ? set(Mmin) : '∅'} = M<sub>${atBreak}</sub>, and every closure between the two is also optimal.`;
      else msg += ' The best closure is unique between two breakpoints.';
      $('ex-msg').innerHTML = msg + ' Lower the price and the best closure grows by whole macroitems.';
      const ok = Mmax === pref && u.cmp(up) === 0;
      st.className = ok ? 'status' : 'status bad';
      st.innerHTML = ok ? `Certificate: among all ${base.closed.length} closures, the largest best one is the prefix M<sub>${r}</sub> of the canonical sequence (<span data-ref="thm:nested">Theorem 1</span>).` : 'Check failed: the enumeration does not agree with the path.';
    } else {
      const cap = new Q(Number($('capc').value), 4), res = analyse(inst, cap);
      $('capc-v').innerHTML = Hq(cap);
      $('k-z').innerHTML = Hq(res.z); $('k-ip').textContent = res.zip;
      $('k-th').innerHTML = res.slack ? '–' : Hq(res.theta); $('k-lh').innerHTML = res.slack ? '0' : Hq(res.lam);
      $('fig-title').textContent = 'Inside each item: p | w, filled up to x; below: region and x';
      drawExample($('ex-graph'), inst, res, {id: 'c', tag: i => (res.region && !res.degenerate ? res.region[i] + ' · ' : '') + 'x = ' + T(res.x[i])});
      drawValue($('ex-plot'), inst, res, cap);
      let msg;
      if (res.slack) msg = `The capacity is at least w(M<sub>${res.q}</sub>) = ${res.W[res.q]}, the weight of the macroitems of positive ratio: it no longer binds, and the best plan is M<sub>${res.q}</sub>, worth ${res.P[res.q]}.`;
      else if (res.degenerate) msg = `The capacity equals w(M<sub>${res.h - 1}</sub>), a corner of the value curve: the best plan is the closure M<sub>${res.h - 1}</sub> itself, worth ${res.P[res.h - 1]}. Between two corners the plan is fractional on exactly one macroitem.`;
      else {
        const Fm = res.Fm, F = Fm ? set(Fm) : '∅';
        msg = `Since w(M<sub>${res.h - 1}</sub>) = ${res.W[res.h - 1]} &lt; c &lt; w(M<sub>${res.h}</sub>) = ${res.W[res.h]}, the split macroitem is I<sub>${res.h}</sub>: x<sup>c</sup> takes the macroitems before it fully (F = ${F}), the same fraction θ = ${Hq(res.theta)} of each item of H = ${set(res.Hm)}, and nothing of Z = ${res.Zm ? set(res.Zm) : '∅'}. ` +
          `Its value is z(c) = p(M<sub>${res.h - 1}</sub>) + λ<sub>h</sub> (c − w(M<sub>${res.h - 1}</sub>)) = ${res.P[res.h - 1]} + ${Hq(res.lam)} · ${Hq(cap.sub(res.W[res.h - 1]))} = ${Hq(res.z)} (<span data-ref="thm:interp">Theorem 3</span>).`;
      }
      $('ex-msg').innerHTML = msg;
      const cert = PCKP.certify(inst, res);
      st.className = cert.ok ? 'status' : 'status bad';
      st.innerHTML = cert.ok ? `Certificate: x<sup>c</sup> is feasible, and its value ${Hq(cert.px)} equals the bound c λ + u(λ) = ${Hq(cert.bound)} at λ = ${Hq(cert.lam)}, with u computed from all the closures: it is optimal.` : 'Check failed: the certificate does not close.';
    }
  }
  document.querySelectorAll('[data-mode]').forEach(b => b.addEventListener('click', () => { mode = b.dataset.mode; update(); }));
  $('lam').addEventListener('input', update); $('capc').addEventListener('input', update);
  $('capc').max = tot * 4;

  // ---- comparison with the values printed in the paper (fixed copy) ----
  const r4 = base, M = r4.macro;
  const xs = (res) => { const g = new Map(); res.x.forEach((v, i) => { const k = v.toString(); if (!g.has(k)) g.set(k, 0); g.set(k, g.get(k) | 1 << i); }); return [...g].sort((a, b) => new Q(...b[0].split('/').map(Number)).cmp(new Q(...a[0].split('/').map(Number)))).map(([v, m]) => `${v} on ${set(m)}`).join('; '); };
  const piece = r => { const P = r4.P[r], Wr = r4.W[r]; return r === 0 ? '0' : `${P} − ${Wr === 1 ? '' : Wr}λ`; };
  const cert = PCKP.certify(inst, r4);
  const rows = [
    ['Items and arcs', 'n = 8, m = 9', `n = ${n}, m = ${inst.arcs.length}`],
    ['Breakpoints λ<sub>1</sub>, λ<sub>2</sub>, λ<sub>3</sub>', '2, 3/2, 1', M.map(m => m.ratio.toString()).join(', ')],
    ['Canonical sequence', 'I1 = {3, 6}, I2 = {1, 2, 5}, I3 = {4, 7, 8}', M.map((m, r) => `I${r + 1} = ${set(m.mask)}`).join(', ')],
    ['Aggregates (p, w, ϱ)', '(4, 2, 2), (6, 4, 3/2), (4, 4, 1)', M.map(m => `(${m.p}, ${m.w}, ${m.ratio})`).join(', ')],
    ['u(λ)', 'max{0, 4 − 2λ, 10 − 6λ, 14 − 10λ}', `max{${[...Array(r4.k + 1).keys()].map(piece).join(', ')}}`],
    ['Items 5 and 8', 'ratio 3 and 3, in I2 and I3', `ratio ${new Q(inst.p[4], inst.w[4])} and ${new Q(inst.p[7], inst.w[7])}, in I${r4.rOf[4] + 1} and I${r4.rOf[7] + 1}`],
    ['At c = 4: h, λ<sub>h</sub>, θ', 'h = 2, λh = 3/2, θ = 1/2', `h = ${r4.h}, λh = ${r4.lam}, θ = ${r4.theta}`],
    ['Regions F, H, Z', 'F = {3, 6}, H = {1, 2, 5}, Z = {4, 7, 8}', `F = ${set(r4.Fm)}, H = ${set(r4.Hm)}, Z = ${set(r4.Zm)}`],
    ['z(4)', '4 + 3/2 · 2 = 7', `${r4.P[r4.h - 1]} + ${r4.lam} · ${new Q(4).sub(r4.W[r4.h - 1])} = ${r4.z}`],
    ['x<sup>c</sup> at c = 4', '1 on {3, 6}; 1/2 on {1, 2, 5}; 0 on {4, 7, 8}', xs(r4)],
    ['Optimal integer solution', '{1, 3, 6}, value 5', `${set(r4.ipSet)}, value ${r4.zip}`],
    ['Bound c λ<sub>h</sub> + u(λ<sub>h</sub>)', '6 + 1 = 7', `${new Q(4).mul(r4.lam)} + ${PCKP.uBrute(inst, r4, r4.lam).u} = ${cert.bound}`],
  ];
  let good = 0;
  $('cmp').innerHTML = rows.map(([q, paper, now]) => {
    const ok = paper === now; good += ok;
    return `<tr><td>${q}</td><td>${paper.replace(/-/g, '−')}</td><td>${now.replace(/-/g, '−')}</td><td class="${ok ? 'ok' : 'ko'}">${ok ? '✓ same' : '✗ differs'}</td></tr>`;
  }).join('');
  $('cmp').dataset.good = good; $('cmp').dataset.total = rows.length;
  update();
});
