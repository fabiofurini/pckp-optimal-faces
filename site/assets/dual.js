// Example 2 (dual.html): the optimal dual face of the running example at capacity 4.  The three flow polyhedra of the
// characterization of the dual face are built from the data and their vertices enumerated exactly (pckp.js).
'use strict';
document.addEventListener('DOMContentLoaded', () => {
  const inst = D.example, n = inst.p.length, $ = id => document.getElementById(id);
  const cap = new Q(4), res = analyse(inst, cap), face = PCKP.dualFace(inst, res), b = res.b;
  const T = q => (q === null || q === undefined ? '–' : q.toString().replace(/-/g, '−'));
  const set = m => '{' + PCKP.bitsOf(m, n).map(i => i + 1).join(', ') + '}';
  const key = ([i, j]) => i + ',' + j, nm = ([i, j]) => `${i + 1}${j + 1}`;
  const st = $('status');
  if (face.F.arcs.length !== 1 || face.Z.arcs.length !== 2 || face.H.verts.length !== 1) {   // the controls are made for this face
    st.className = 'status bad'; st.textContent = 'Unexpected shape of the dual face: the controls of this page do not apply.'; return;
  }
  const region = i => res.region[i];
  const inR = ([i, j]) => region(i) === region(j);
  const aF = face.F.arcs[0], [aZ1, aZ2] = face.Z.arcs;                      // (6,3); (7,4), (8,7)
  const Fv = face.F.verts.map(v => v[0]).sort((x, y) => x.cmp(y)), lo = Fv[0], hi = Fv[Fv.length - 1];
  const step = new Q(1, 8);
  const flowH = new Map(face.H.arcs.map((a, k) => [key(a), face.H.verts[0][k]]));
  const state = {f: face.canon.get(key(aF)), z: [face.canon.get(key(aZ1)), face.canon.get(key(aZ2))]};

  // ---- slider for the flow on the arc of F ----
  const sl = $('a63');
  sl.max = hi.sub(lo).div(step).val; sl.value = state.f.sub(lo).div(step).val;
  $('a63').setAttribute('aria-label', `flow on the arc (${aF[0] + 1}, ${aF[1] + 1})`);
  sl.addEventListener('input', () => { state.f = lo.add(step.mul(Number(sl.value))); update(); });

  // ---- 2D picker for the two arcs of Z ----
  const pk = $('picker'), V = face.Z.verts;
  const xs = V.map(v => v[0].val), ys = V.map(v => v[1].val);
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const PW = 300, PH = 220, pad = 34, padL = 72, sc = Math.min((PW - padL - pad) / (x1 - x0 || 1), (PH - 2 * pad) / (y1 - y0 || 1));
  const PX = x => padL + (x - x0) * sc, PY = y => PH - pad - (y - y0) * sc;
  pk.setAttribute('viewBox', `0 0 ${PW} ${PH}`);
  const cx = xs.reduce((a, c) => a + c, 0) / V.length, cy = ys.reduce((a, c) => a + c, 0) / V.length;
  const order = V.slice().sort((a, c) => Math.atan2(a[1].val - cy, a[0].val - cx) - Math.atan2(c[1].val - cy, c[0].val - cx));
  el('polygon', {class: 'poly', points: order.map(v => `${PX(v[0].val)},${PY(v[1].val)}`).join(' ')}, pk);
  for (const v of V) {
    const t = el('text', {x: PX(v[0].val) + (v[0].val > cx ? 6 : -6), y: PY(v[1].val) + (v[1].val > cy ? -6 : 14), 'text-anchor': v[0].val > cx ? 'start' : 'end'}, pk);
    t.textContent = `(${T(v[0])}, ${T(v[1])})`;
  }
  const lab = el('text', {x: PW - 4, y: PH - 6, 'text-anchor': 'end'}, pk); lab.textContent = `α${nm(aZ1)} →`;
  const lab2 = el('text', {x: 4, y: 12}, pk); lab2.textContent = `↑ α${nm(aZ2)}`;
  const canonZ = [face.canon.get(key(aZ1)), face.canon.get(key(aZ2))];
  el('circle', {class: 'cp', cx: PX(canonZ[0].val), cy: PY(canonZ[1].val), r: 8}, pk);
  const dot = el('circle', {class: 'pt', r: 6.5}, pk);
  const feasZ = a => face.Z.nodes.every(i => face.Z.div(a, i).cmp(b[i]) >= 0) && a.every(v => v.cmp(0) >= 0);
  function pick(e){
    const r = pk.getBoundingClientRect(), sx = PW / r.width, sy = PH / r.height;
    const X = x0 + ((e.clientX - r.left) * sx - padL) / sc, Y = y0 + (PH - pad - (e.clientY - r.top) * sy) / sc;
    const a = [new Q(Math.round(X * 8), 8), new Q(Math.round(Y * 8), 8)];
    if (feasZ(a)) { state.z = a; update(); }
  }
  let drag = false;
  pk.addEventListener('pointerdown', e => { drag = true; pk.setPointerCapture(e.pointerId); pick(e); });
  pk.addEventListener('pointermove', e => { if (drag) pick(e); });
  pk.addEventListener('pointerup', () => { drag = false; });

  // ---- buttons: the canonical point and, for each item of F and Z, a point of the face where its reduced cost is largest ----
  const presets = [['Canonical point', () => { state.f = face.canon.get(key(aF)); state.z = canonZ.slice(); }]];
  for (const i of face.F.nodes) presets.push([`Best for item ${i + 1}`, () => { state.f = face.F.verts.reduce((m, v) => (m === null || b[i].sub(face.F.div(v, i)).cmp(b[i].sub(face.F.div([m], i))) > 0 ? v[0] : m), null); }]);
  for (const i of face.Z.nodes) presets.push([`Best for item ${i + 1}`, () => { state.z = face.Z.verts.reduce((m, v) => (m === null || face.Z.div(v, i).cmp(face.Z.div(m, i)) > 0 ? v.slice() : m), null); }]);
  $('presets').innerHTML = presets.map(([t], k) => `<button class="btn-sm" type="button" data-k="${k}">${t}</button>`).join('');
  $('presets').addEventListener('click', e => { const bt = e.target.closest('button'); if (!bt) return; presets[Number(bt.dataset.k)][1](); sl.value = state.f.sub(lo).div(step).val; update(); });

  function flowOf(a){
    const k = key(a);
    if (k === key(aF)) return state.f;
    if (k === key(aZ1)) return state.z[0];
    if (k === key(aZ2)) return state.z[1];
    if (flowH.has(k)) return flowH.get(k);
    return ZERO;                                                            // level-crossing arcs
  }
  function update(){
    const div = new Array(n).fill(ZERO);
    for (const a of inst.arcs) { const f = flowOf(a); div[a[0]] = div[a[0]].add(f); div[a[1]] = div[a[1]].sub(f); }
    const mu = div.map((d, i) => region(i) === 'F' ? b[i].sub(d) : ZERO);
    const s = div.map((d, i) => region(i) === 'Z' ? d.sub(b[i]) : ZERO);
    const rc = i => region(i) === 'F' ? mu[i] : region(i) === 'Z' ? s[i] : null;
    const obj = cap.mul(res.lam).add(mu.reduce((x, y) => x.add(y), ZERO));
    const feasible = inst.arcs.every(a => flowOf(a).cmp(0) >= 0) && mu.every(v => v.cmp(0) >= 0) && s.every(v => v.cmp(0) >= 0) &&
                     res.region.every((r, i) => r !== 'H' || div[i].cmp(b[i]) === 0);
    const ok = feasible && obj.cmp(res.z) === 0;
    st.className = ok ? 'status' : 'status bad';
    st.innerHTML = ok ? `Certificate: this point is dual feasible and its objective c λ + Σ μ = ${obj.html()} equals z(4) = ${res.z.html()}, so it is a dual optimum.` : 'This point is not dual optimal.';
    $('a63-v').innerHTML = state.f.html(); $('aZ-v').innerHTML = `(${state.z[0].html()}, ${state.z[1].html()})`;
    dot.setAttribute('cx', PX(state.z[0].val)); dot.setAttribute('cy', PY(state.z[1].val));
    $('k-lam').innerHTML = res.lam.html(); $('k-obj').innerHTML = obj.html();
    $('k-sum').innerHTML = face.Z.nodes.reduce((x, i) => x.add(s[i]), ZERO).html(); $('k-dim').textContent = face.dim;
    drawExample($('ex-graph'), inst, res, {id: 'd', fill: () => null, label: i => T(b[i]),
      tag: i => region(i) + (rc(i) ? (region(i) === 'F' ? ' · μ = ' : ' · s = ') + T(rc(i)) : ''),
      arcClass: (i, j) => inR([i, j]) ? '' : 'lc', arcLabel: (i, j) => inR([i, j]) ? T(flowOf([i, j])) : ''});
    $('rows').innerHTML = inst.p.map((_, i) => {
      const r = region(i), best = face.strongest[i], here = rc(i), atBest = best && here && here.cmp(best) === 0;
      return `<tr><td>${i + 1}</td><td><span class="tag ${r}">${r}</span></td><td class="num">${b[i].html()}</td><td class="num">${div[i].html()}</td>` +
        `<td class="num">${here ? (atBest ? '<b>' + here.html() + '</b>' : here.html()) : '–'}</td><td class="num">${res.canon[i] ? res.canon[i].html() : '–'}</td><td class="num">${best ? best.html() : '–'}</td></tr>`;
    }).join('');
  }

  // ---- the classes read from one dual optimum ----
  const S = PCKP.split(inst, res), fl = S.flow;
  const resid = [];
  fl.arcs.forEach((a, k) => { resid.push(`${a[0] + 1}→${a[1] + 1}`); if (fl.alpha[k].cmp(0) > 0) resid.push(`${a[1] + 1}→${a[0] + 1}`); });
  const nH = PCKP.bitsOf(res.Hm, n).length, AH = res.AH.length, E0 = res.E0.length;
  $('classes').innerHTML =
    `<p>In every dual optimum the flows inside H = ${set(res.Hm)} are ${fl.arcs.map((a, k) => `α<sub>${nm(a)}</sub> = ${fl.alpha[k].html()}`).join(' and ')}. ` +
    `The residual graph on H has the arcs ${resid.join(', ')}: every precedence arc, and the reverse of every arc that carries flow. ` +
    `Its strongly connected components are ${S.scc.map(set).join(', ')}: ${S.scc.length === 1 ? 'one class, so k<sub>0</sub> = 1 and the optimal solution x<sup>c</sup> is unique' : S.scc.length + ' classes'}. ` +
    `${E0 ? E0 + ' arcs join different classes and carry no flow in any dual optimum.' : 'No arc of H joins two different classes (E<sub>0</sub> = ∅).'}</p>` +
    `<p>The dimension of the dual face is |A(F)| + |A(Z)| + |A(H) \\ E<sub>0</sub>| − |H| + k<sub>0</sub> = ${res.AF} + ${res.AZ} + ${AH - E0} − ${nH} + ${res.k0} = ${S.dualViaClasses}, ` +
    `and k<sub>0</sub> = dim X*(4) + 1 = ${res.dimPrimal} + 1. Inside H the freedom is the sum over the classes K of |A(K)| − |K| + 1, here ${S.dimQH}: the flows of H are forced, and the ${face.dim} dimensions of the face come from F (${face.F.dim}) and Z (${face.Z.dim}). ` +
    `The vertex enumeration of this page gives the same dimension, ${face.dim}. ${S.lemma6 ? '<span class="live-tag">checked: the components are the inseparability classes computed from the tight subsets</span>' : '<b>check failed</b>'}</p>` +
    `<p>With several classes the flows between them vanish and the freedom of H lies inside each class: try the preset “Two classes” of the <a href="explore.html#two-classes" style="text-decoration:underline;color:var(--red)">playground</a>.</p>`;

  // ---- comparison with the values printed in the paper (fixed copy) ----
  const pr = (pre, idx, vals) => idx.map(i => `${pre}${i + 1} = ${T(vals[i])}`).join(', ');
  const Fi = face.F.nodes, Zi = face.Z.nodes;
  const lc = inst.arcs.filter(a => !inR(a)).map(a => `(${a[0] + 1},${a[1] + 1})`).join(', ');
  const closedZ = i => { const out = []; for (let C = res.Zm; C; C = (C - 1) & res.Zm) if ((C >> i & 1) && inst.arcs.every(([u, v]) => !((C >> u & 1) && (res.Zm >> v & 1) && !(C >> v & 1)))) out.push(C); return out; };
  const zcost = C => PCKP.bitsOf(C, n).reduce((x, j) => x.sub(b[j]), ZERO);
  const coF = i => { const out = []; for (let T2 = res.Fm; T2; T2 = (T2 - 1) & res.Fm) if ((T2 >> i & 1) && inst.arcs.every(([u, v]) => !((res.Fm >> u & 1) && (T2 >> v & 1) && !(T2 >> u & 1)))) out.push(T2); return out.sort((x, y) => x - y); };
  const fcost = T2 => PCKP.bitsOf(T2, n).reduce((x, j) => x.add(b[j]), ZERO);
  const zvals = face.Z.verts.map(v => Zi.reduce((x, i) => x.add(face.Z.div(v, i).sub(b[i])), ZERO).toString());
  const canonObj = cap.mul(res.lam).add(Fi.reduce((x, i) => x.add(res.canon[i]), ZERO));
  const rows = [
    ['λ on the whole face', '3/2', T(res.lam)],
    ['Level-crossing arcs (no flow)', '(5,6), (7,3), (8,5), (8,6)', lc],
    ['Flows forced on H', 'α51 = 1/2, α52 = 5/2', face.H.arcs.map((a, k) => `α${nm(a)} = ${T(face.H.verts[0][k])}`).join(', ')],
    ['Range of α63 on F', '[5/2, 7/2]', `[${T(lo)}, ${T(hi)}]`],
    ['Triangle of (α74, α87) on Z', '(2, 3/2), (4, 3/2), (4, 7/2)', V.map(v => `(${T(v[0])}, ${T(v[1])})`).sort().join(', ')],
    ['dim D*(4)', '1 + 2 + (2 − 3 + 1) = 3', `${res.AF} + ${res.AZ} + (${AH - E0} − ${nH} + ${res.k0}) = ${face.dim}`],
    ['Inseparability classes, k<sub>0</sub>', '{1, 2, 5}, k0 = 1', `${S.scc.map(set).join(', ')}, k0 = ${res.k0}`],
    ['Canonical point', 'α63 = 3, (α74, α87) = (3, 2)', `α${nm(aF)} = ${T(face.canon.get(key(aF)))}, (α${nm(aZ1)}, α${nm(aZ2)}) = (${T(canonZ[0])}, ${T(canonZ[1])})`],
    ['Its objective', '4 · 3/2 + 1 = 7', `4 · ${T(res.lam)} + ${T(Fi.reduce((x, i) => x.add(res.canon[i]), ZERO))} = ${T(canonObj)}`],
    ['Canonical reduced costs', 'μ3 = 1/2, μ6 = 1/2; s4 = 1, s7 = 1/2, s8 = 1/2', pr('μ', Fi, res.canon) + '; ' + pr('s', Zi, res.canon)],
    ['Strongest, closure formulas', 'μ3 = 1, μ6 = 1; s4 = 2, s7 = 2, s8 = 2', pr('μ', Fi, res.best) + '; ' + pr('s', Zi, res.best)],
    ['Strongest, maxima over the face', 'μ3 = 1, μ6 = 1; s4 = 2, s7 = 2, s8 = 2', pr('μ', Fi, face.strongest) + '; ' + pr('s', Zi, face.strongest)],
    ['Closed subsets of Z with item 4', '{4}: 4, {4, 7}: 7/2, {4, 7, 8}: 2', closedZ(3).sort((x, y) => PCKP.bitsOf(x, n).length - PCKP.bitsOf(y, n).length).map(C => `${set(C)}: ${T(zcost(C))}`).join(', ')],
    ['Co-closed subsets of F with item 6', '{6}: 7/2, {3, 6}: 1', coF(5).sort((x, y) => PCKP.bitsOf(x, n).length - PCKP.bitsOf(y, n).length).map(C => `${set(C)}: ${T(fcost(C))}`).join(', ')],
    ['s4 + s7 + s8 on the face', '2 at every vertex', [...new Set(zvals)].length === 1 ? `${zvals[0]} at every vertex` : zvals.join(', ')],
    ['Integer bounds', 'with 4, 7 or 8: ≤ 5; without 3 or 6: ≤ 6',
      `with ${Zi.map(i => i + 1).join(', ').replace(/, (\d+)$/, ' or $1')}: ≤ ${T(res.z.sub(Zi.map(i => face.strongest[i]).reduce((x, y) => x.cmp(y) <= 0 ? x : y)))}; without ${Fi.map(i => i + 1).join(' or ')}: ≤ ${T(res.z.sub(Fi.map(i => face.strongest[i]).reduce((x, y) => x.cmp(y) <= 0 ? x : y)))}`],
  ];
  $('cmp').innerHTML = rows.map(([q, paper, now]) => {
    const ok = paper === now;
    return `<tr><td>${q}</td><td>${paper.replace(/-/g, '−')}</td><td>${now.replace(/-/g, '−')}</td><td class="${ok ? 'ok' : 'ko'}">${ok ? '✓ same' : '✗ differs'}</td></tr>`;
  }).join('');
  update();
});
