// Exact computations on a small PCKP instance (up to about 14 items), by enumeration of the closures, in rational
// arithmetic.  Notation of the paper: items 0..n-1 (shown as 1..n), profits p, positive weights w, arcs [i, j]
// meaning that j is a predecessor of i (x_i <= x_j).  Everything here follows the statements of the paper:
// canonical sequence (recursive maximum-ratio extraction), LP solution x^c, regions F, H, Z, optimal faces and the
// strongest reduced costs s*, mu* of prop:reduced.
'use strict';
function gcd(a, b){ a = Math.abs(a); b = Math.abs(b); while (b) [a, b] = [b, a % b]; return a || 1; }
class Q {
  constructor(n, d = 1){ if (d < 0) { n = -n; d = -d; } const g = gcd(n, d); this.n = n / g; this.d = d / g; }
  static of(x){ return x instanceof Q ? x : new Q(x, 1); }
  add(o){ o = Q.of(o); return new Q(this.n * o.d + o.n * this.d, this.d * o.d); }
  sub(o){ o = Q.of(o); return new Q(this.n * o.d - o.n * this.d, this.d * o.d); }
  mul(o){ o = Q.of(o); return new Q(this.n * o.n, this.d * o.d); }
  div(o){ o = Q.of(o); return new Q(this.n * o.d, this.d * o.n); }
  cmp(o){ o = Q.of(o); return Math.sign(this.n * o.d - o.n * this.d); }
  get val(){ return this.n / this.d; }
  toString(){ return this.d === 1 ? String(this.n) : `${this.n}/${this.d}`; }
  html(){ return this.d === 1 ? String(this.n).replace('-', '−') : `${this.n < 0 ? '−' : ''}<sup>${Math.abs(this.n)}</sup>⁄<sub>${this.d}</sub>`; }
}
const ZERO = new Q(0);

function analyse(inst, cap){
  const {p, w, arcs} = inst, n = p.length, full = (1 << n) - 1;
  const req = Array.from({length: n}, () => []);
  for (const [i, j] of arcs) req[i].push(j);
  const bits = m => { const out = []; for (let i = 0; i < n; i++) if (m >> i & 1) out.push(i); return out; };
  const sum = (m, v) => { let s = 0; for (let i = 0; i < n; i++) if (m >> i & 1) s += v[i]; return s; };
  const closedIn = (m, U) => { for (let i = 0; i < n; i++) if (m >> i & 1) for (const j of req[i]) if (U >> j & 1 && !(m >> j & 1)) return false; return true; };
  const closed = [];
  for (let m = 0; m <= full; m++) if (closedIn(m, full)) closed.push(m);

  // canonical sequence: from M, the largest closed set C > M of maximum ratio p(C\M)/w(C\M)
  const macro = []; let M = 0;
  while (M !== full) {
    let best = null, U = 0;
    for (const C of closed) {
      if ((C & M) !== M || C === M) continue;
      const D = C & ~M, r = new Q(sum(D, p), sum(D, w));
      const t = best ? r.cmp(best) : 1;
      if (t > 0) { best = r; U = C; } else if (t === 0) U |= C;
    }
    const I = U & ~M;
    macro.push({mask: I, items: bits(I), p: sum(I, p), w: sum(I, w), ratio: new Q(sum(I, p), sum(I, w))});
    M = U;
  }
  const k = macro.length, q = macro.filter(m => m.ratio.n > 0).length;
  const W = [0], P = [0];
  for (const m of macro) { W.push(W[W.length - 1] + m.w); P.push(P[P.length - 1] + m.p); }
  const rOf = new Array(n); macro.forEach((m, r) => m.items.forEach(i => rOf[i] = r));
  const res = {n, macro, k, q, W, P, rOf, closed, req, full, cap};

  // integer optimum: the best closed set within the capacity
  let zip = -Infinity, ipSet = 0;
  const feas = new Set();                                  // values of the feasible integer solutions
  for (const C of closed) if (cap.cmp(sum(C, w)) >= 0) { const v = sum(C, p); feas.add(v); if (v > zip) { zip = v; ipSet = C; } }
  res.zip = zip; res.ipSet = ipSet; res.feasVals = [...feas].sort((a, b) => a - b);

  // LP solution x^c 
  const x = new Array(n).fill(ZERO);
  if (cap.cmp(W[q]) >= 0) {                       // the capacity does not bind: the positive part M_q
    for (let r = 0; r < q; r++) for (const i of macro[r].items) x[i] = new Q(1);
    Object.assign(res, {x, z: new Q(P[q]), slack: true, degenerate: true});
    return res;
  }
  let h = 1; while (cap.cmp(W[h]) >= 0) h++;     // W[h-1] <= c < W[h]
  const theta = cap.sub(W[h - 1]).div(macro[h - 1].w);
  for (let r = 0; r < h - 1; r++) for (const i of macro[r].items) x[i] = new Q(1);
  for (const i of macro[h - 1].items) x[i] = theta;
  const z = new Q(P[h - 1]).add(theta.mul(macro[h - 1].p));
  Object.assign(res, {x, z, h, theta, lam: macro[h - 1].ratio, slack: false, degenerate: theta.n === 0});
  let Fm = 0; for (let r = 0; r < h - 1; r++) Fm |= macro[r].mask;
  const Hm = macro[h - 1].mask, Zm = full & ~Fm & ~Hm;
  res.region = Array.from({length: n}, (_, i) => Fm >> i & 1 ? 'F' : Hm >> i & 1 ? 'H' : 'Z');
  Object.assign(res, {Fm, Hm, Zm});
  if (res.degenerate) return res;

  const lam = res.lam, b = Array.from({length: n}, (_, i) => new Q(p[i]).sub(lam.mul(w[i])));
  const bsum = m => { let s = ZERO; for (let i = 0; i < n; i++) if (m >> i & 1) s = s.add(b[i]); return s; };
  // tight subsets of H : relatively closed L, with M_{h-1} u L closed, and b(L) = 0
  const tight = [];
  for (let L = Hm; ; L = (L - 1) & Hm) { if (closedIn(Fm | L, full) && bsum(L).n === 0) tight.push(L); if (L === 0) break; }
  const sig = i => tight.map(L => L >> i & 1).join('');
  const cls = new Map(); for (const i of macro[h - 1].items) { const s = sig(i); if (!cls.has(s)) cls.set(s, []); cls.get(s).push(i); }
  res.tight = tight;
  res.classes = [...cls.values()]; res.k0 = res.classes.length; res.dimPrimal = res.k0 - 1;
  // dual face (thm:dualdim): |A(F)| + |A(Z)| + |A(H) \ E0| - |H| + kappa(H0)
  const inside = (m, a) => (m >> a[0] & 1) && (m >> a[1] & 1);
  const AF = arcs.filter(a => inside(Fm, a)).length, AZ = arcs.filter(a => inside(Zm, a)).length;
  const AH = arcs.filter(a => inside(Hm, a));
  const E0 = AH.filter(([i, j]) => tight.some(L => (L >> j & 1) && !(L >> i & 1)));
  const H0 = AH.filter(a => !E0.includes(a));
  const par = Array.from({length: n}, (_, i) => i), find = i => par[i] === i ? i : (par[i] = find(par[i]));
  for (const [i, j] of H0) par[find(i)] = find(j);
  const kappa = new Set(macro[h - 1].items.map(find)).size;
  res.dimDual = AF + AZ + H0.length - macro[h - 1].items.length + kappa;
  Object.assign(res, {AF, AZ, AH, E0, kappa});
  // reduced costs: canonical dual optimum and the strongest over the dual face (prop:reduced)
  res.canon = new Array(n).fill(null); res.best = new Array(n).fill(null);
  for (let i = 0; i < n; i++) {
    const r = rOf[i];
    if (res.region[i] === 'Z') res.canon[i] = macro[h - 1].ratio.sub(macro[r].ratio).mul(w[i]);
    if (res.region[i] === 'F') res.canon[i] = macro[r].ratio.sub(macro[h - 1].ratio).mul(w[i]);
  }
  const reqIn = (m, U) => closedIn(m, U);                   // closed within the subgraph induced by U
  const coClosedIn = (T, U) => { for (const [i, j] of arcs) if ((U >> i & 1) && (T >> j & 1) && !(T >> i & 1)) return false; return true; };
  for (let C = Zm; C; C = (C - 1) & Zm) if (reqIn(C, Zm)) {
    const v = bsum(C).mul(-1);
    for (const i of bits(C)) if (!res.best[i] || v.cmp(res.best[i]) < 0) res.best[i] = v;
  }
  for (let T = Fm; T; T = (T - 1) & Fm) if (coClosedIn(T, Fm)) {
    const v = bsum(T);
    for (const i of bits(T)) if (!res.best[i] || v.cmp(res.best[i]) < 0) res.best[i] = v;
  }
  res.b = b;
  return res;
}

// ---------------------------------------------------------------------------------------------------------------
// Further exact computations for the example pages (path.html, dual.html, the playground of explore.html).
// Everything is computed from the data of the instance; the "brute" functions enumerate all closures and serve as
// independent checks of the statements of the paper.
const PCKP = (() => {
  const bitsOf = (m, n) => { const out = []; for (let i = 0; i < n; i++) if (m >> i & 1) out.push(i); return out; };
  const qsum = (m, v, n) => { let s = ZERO; for (let i = 0; i < n; i++) if (m >> i & 1) s = s.add(v[i]); return s; };
  const popw = (m, w, n) => { let s = 0; for (let i = 0; i < n; i++) if (m >> i & 1) s += w[i]; return s; };
  const QMAX = (a, b) => a === null ? b : b === null ? a : (a.cmp(b) >= 0 ? a : b);

  // u(lambda) = max over all closures of p(C) - lambda w(C), and the maximal optimal closure (union of the optimal ones)
  function uBrute(inst, res, lam){
    const n = res.n; let best = null, U = 0;
    for (const C of res.closed) {
      const v = new Q(popw(C, inst.p, n)).sub(lam.mul(popw(C, inst.w, n)));
      const t = best === null ? 1 : v.cmp(best);
      if (t > 0) { best = v; U = C; } else if (t === 0) U |= C;
    }
    return {u: best, Mmax: U};
  }
  // u(lambda) from the prefixes of the canonical sequence (thm:nested)
  function uPath(res, lam){ let best = null; for (let r = 0; r <= res.k; r++) best = QMAX(best, new Q(res.P[r]).sub(lam.mul(res.W[r]))); return best; }
  // index r of the prefix M_r that thm:nested gives as the maximal optimal closure at lambda (lambda_{r+1} < lambda <= lambda_r)
  function prefixAt(res, lam){ let r = 0; while (r < res.k && res.macro[r].ratio.cmp(lam) >= 0) r++; return r; }
  function prefixMask(res, r){ let m = 0; for (let j = 0; j < r; j++) m |= res.macro[j].mask; return m; }

  // optimality certificate of z(c): x^c is feasible, p.x^c = z(c), and the Lagrangian bound c*lambda + u(lambda) with
  // u computed by enumeration equals z(c) (lambda = lambda_h, or 0 when the capacity does not bind)
  function certify(inst, res){
    const n = res.n, x = res.x;
    let px = ZERO, wx = ZERO, prec = true;
    for (let i = 0; i < n; i++) { px = px.add(x[i].mul(inst.p[i])); wx = wx.add(x[i].mul(inst.w[i])); }
    for (const [i, j] of inst.arcs) if (x[i].cmp(x[j]) > 0) prec = false;
    const box = x.every(v => v.cmp(0) >= 0 && v.cmp(1) <= 0);
    const lam = res.slack ? ZERO : res.lam;
    const bound = res.cap.mul(lam).add(uBrute(inst, res, lam).u);
    return {ok: prec && box && wx.cmp(res.cap) <= 0 && px.cmp(res.z) === 0 && bound.cmp(res.z) === 0, px, wx, bound, lam};
  }

  // cl(t): t with all its direct and indirect predecessors; up(t): t with all the items that require it
  function reach(n, adj, t){ const seen = 1 << t, st = [t]; let m = seen; while (st.length) { const u = st.pop(); for (const v of adj[u]) if (!(m >> v & 1)) { m |= 1 << v; st.push(v); } } return m; }
  function closureOf(inst, t){ const adj = inst.p.map(() => []); for (const [i, j] of inst.arcs) adj[i].push(j); return reach(inst.p.length, adj, t); }
  function requirersOf(inst, t){ const adj = inst.p.map(() => []); for (const [i, j] of inst.arcs) adj[j].push(i); return reach(inst.p.length, adj, t); }

  // z(c | x = 1 on `one`, x = 0 on `zero`), one closed and zero closed under requirers: again a PCKP relaxation
  function zFixed(inst, cap, one, zero){
    const n = inst.p.length, keep = [], idx = new Array(n).fill(-1);
    for (let i = 0; i < n; i++) if (!(one >> i & 1) && !(zero >> i & 1)) { idx[i] = keep.length; keep.push(i); }
    const rest = cap.sub(popw(one, inst.w, n));
    if (rest.cmp(0) < 0) return null;                                    // infeasible branch
    const sub = {p: keep.map(i => inst.p[i]), w: keep.map(i => inst.w[i]),
                 arcs: inst.arcs.filter(([i, j]) => idx[i] >= 0 && idx[j] >= 0).map(([i, j]) => [idx[i], idx[j]])};
    const tot = sub.w.reduce((a, b) => a + b, 0);
    const r = analyse(sub, rest.cmp(tot) > 0 ? new Q(tot) : rest);
    return new Q(popw(one, inst.p, n)).add(r.z);
  }

  // A flow on A(H) with divergence b (div = outflow - inflow), by augmenting paths in exact arithmetic
  function flowOnH(inst, res){
    const n = res.n, H = bitsOf(res.Hm, n), arcs = res.AH, b = res.b;
    const S = n, T = n + 1, E = [];                                       // edges: {u, v, cap (Q or null = infinite), f}
    const add = (u, v, cap) => { E.push({u, v, cap, f: ZERO}); };
    for (const i of H) { if (b[i].cmp(0) > 0) add(S, i, b[i]); else if (b[i].cmp(0) < 0) add(i, T, b[i].mul(-1)); }
    const arcE = arcs.map(([i, j]) => { add(i, j, null); return E.length - 1; });
    const resid = e => e.cap === null ? null : e.cap.sub(e.f);
    for (;;) {                                                            // BFS in the residual network
      const prev = new Map([[S, null]]), queue = [S];
      while (queue.length && !prev.has(T)) {
        const u = queue.shift();
        E.forEach((e, k) => {
          if (e.u === u && !prev.has(e.v) && (e.cap === null || resid(e).cmp(0) > 0)) { prev.set(e.v, [k, 1]); queue.push(e.v); }
          if (e.v === u && !prev.has(e.u) && e.f.cmp(0) > 0) { prev.set(e.u, [k, -1]); queue.push(e.u); }
        });
      }
      if (!prev.has(T)) break;
      let delta = null, v = T;
      while (v !== S) { const [k, d] = prev.get(v), e = E[k]; const r = d > 0 ? resid(e) : e.f; if (r !== null && (delta === null || r.cmp(delta) < 0)) delta = r; v = d > 0 ? e.u : e.v; }
      v = T;
      while (v !== S) { const [k, d] = prev.get(v), e = E[k]; e.f = d > 0 ? e.f.add(delta) : e.f.sub(delta); v = d > 0 ? e.u : e.v; }
    }
    const alpha = arcE.map(k => E[k].f);
    const div = new Array(n).fill(ZERO);
    arcs.forEach(([i, j], k) => { div[i] = div[i].add(alpha[k]); div[j] = div[j].sub(alpha[k]); });
    const ok = H.every(i => div[i].cmp(b[i]) === 0);
    return {arcs, alpha, ok};
  }
  // strongly connected components of a digraph on the items of `nodes` (adjacency lists), as bit masks
  function sccs(nodes, adjOf){
    const n = Math.max(...nodes, 0) + 1, adj = Array.from({length: n}, () => []);
    adjOf(adj);
    const R = {}; for (const s of nodes) R[s] = reach(n, adj, s);
    const out = [], done = new Set();
    for (const s of nodes) { if (done.has(s)) continue; let c = 0; for (const t of nodes) if ((R[s] >> t & 1) && (R[t] >> s & 1)) { c |= 1 << t; done.add(t); } out.push(c); }
    return out;
  }

  // Inseparability classes, their order, the critical class, and their checks (lem:chains, lem:residual; lem:updown and cor:critical of v2.3, not in the submitted paper)
  function split(inst, res){
    if (res.slack || res.degenerate) return null;
    const n = res.n, Hm = res.Hm, cls = res.classes.map(K => K.reduce((m, i) => m | 1 << i, 0));
    const tight = res.tight;
    const down = cls.map(K => tight.filter(L => (L & K) === K).reduce((a, L) => a & L, Hm));   // L_K = ↓K
    const up = cls.map(K => cls.reduce((m, K2, j) => ((down[j] & K) === K ? m | K2 : m), 0)); // ↑K
    const cp = res.cap.sub(res.W[res.h - 1]);                                                  // c' = c - w(F)
    const info = cls.map((K, a) => {
      const wd = popw(down[a], inst.w, n), wu = popw(Hm & ~up[a], inst.w, n);
      const largest = tight.filter(L => (L & K) === 0).reduce((m, L) => m | L, 0);           // lem:updown
      return {mask: K, items: bitsOf(K, n), down: down[a], up: up[a], wDown: wd, wNotUp: wu,
              critical: cp.cmp(wu) > 0 && cp.cmp(wd) < 0, lemmaUpOk: largest === (Hm & ~up[a])};
    });
    const order = info.map((K, a) => info.map((K2, b2) => a !== b2 && (K2.mask & K.down) === K2.mask)); // order[a][b]: K_b ⪯ K_a
    // branching on one item of H: both children against z(c) (cor:critical (a) of v2.3)
    const branches = bitsOf(Hm, n).map(t => {
      const z1 = zFixed(inst, res.cap, closureOf(inst, t), 0), z0 = zFixed(inst, res.cap, 0, requirersOf(inst, t));
      const U = QMAX(z1, z0), a = info.findIndex(K => K.mask >> t & 1);
      return {t, z1, z0, U, decreases: U === null || U.cmp(res.z) < 0, cls: a, ok: (U === null || U.cmp(res.z) < 0) === info[a].critical};
    });
    // lem:residual: the classes are the strongly connected components of the residual digraph of a flow of Q_H
    const fl = flowOnH(inst, res);
    const H = bitsOf(Hm, n);
    const scc = sccs(H, adj => fl.arcs.forEach(([i, j], k) => { adj[i].push(j); if (fl.alpha[k].cmp(0) > 0) adj[j].push(i); }));
    const same = (A, B) => A.length === B.length && A.every(x => B.includes(x));
    const cid = i => cls.findIndex(K => K >> i & 1);
    const between = res.AH.filter(([i, j]) => cid(i) !== cid(j));
    const E0same = between.length === res.E0.length && between.every(a => res.E0.includes(a));
    const AK = cls.map(K => res.AH.filter(([i, j]) => (K >> i & 1) && (K >> j & 1)).length);
    const dimQH = cls.reduce((s, K, a) => s + AK[a] - bitsOf(K, n).length + 1, 0);
    return {cp, info, order, branches, critical: info.findIndex(K => K.critical), flow: fl, scc,
            lemma6: fl.ok && same(scc, cls) && E0same && res.kappa === cls.length, dimQH,
            dualViaClasses: res.AF + res.AZ + res.AH.length - res.E0.length - H.length + res.k0};
  }

  // ---- the dual face, region by region (thm:dualface): vertices of Q_F, Q_H, Q_Z by exact vertex enumeration ----
  function solve(A, b){                                    // Gaussian elimination in Q; null if singular
    const d = A.length, M = A.map((r, i) => r.concat([b[i]]));
    for (let c = 0; c < d; c++) {
      let p = c; while (p < d && M[p][c].n === 0) p++;
      if (p === d) return null;
      [M[c], M[p]] = [M[p], M[c]];
      for (let r = 0; r < d; r++) if (r !== c && M[r][c].n !== 0) { const f = M[r][c].div(M[c][c]); for (let k = c; k <= d; k++) M[r][k] = M[r][k].sub(f.mul(M[c][k])); }
    }
    return M.map((r, i) => r[d].div(r[i]));
  }
  function combos(m, d){ const out = []; const rec = (s, acc) => { if (acc.length === d) { out.push(acc.slice()); return; } for (let i = s; i < m; i++) { acc.push(i); rec(i + 1, acc); acc.pop(); } }; rec(0, []); return out; }
  // region R (mask), sense 'le' (F), 'eq' (H), 'ge' (Z): {arcs, nodes, rows, vertices}
  function regionFace(inst, res, R, sense){
    const n = res.n, nodes = bitsOf(R, n), arcs = inst.arcs.filter(([i, j]) => (R >> i & 1) && (R >> j & 1)), d = arcs.length, b = res.b;
    const divRow = i => arcs.map(([a, c]) => new Q(a === i ? 1 : c === i ? -1 : 0));
    const rows = [];                                         // each row: g . alpha <= h
    for (const i of nodes) {
      if (sense !== 'ge') rows.push({g: divRow(i), h: b[i]});
      if (sense !== 'le') rows.push({g: divRow(i).map(v => v.mul(-1)), h: b[i].mul(-1)});
    }
    for (let k = 0; k < d; k++) rows.push({g: arcs.map((_, l) => new Q(l === k ? -1 : 0)), h: ZERO});
    const feas = a => rows.every(r => r.g.reduce((s, g, k) => s.add(g.mul(a[k])), ZERO).cmp(r.h) <= 0);
    const verts = [];
    if (d === 0) verts.push([]);
    else for (const S of combos(rows.length, d)) {
      const a = solve(S.map(k => rows[k].g), S.map(k => rows[k].h));
      if (a && feas(a) && !verts.some(v => v.every((x, k) => x.cmp(a[k]) === 0))) verts.push(a);
    }
    const div = (a, i) => arcs.reduce((s, [u, v], k) => u === i ? s.add(a[k]) : v === i ? s.sub(a[k]) : s, ZERO);
    return {nodes, arcs, verts, div, dim: rank(verts.slice(1).map(v => v.map((x, k) => x.sub(verts[0][k]))))};
  }
  function rank(V){
    const M = V.map(r => r.slice()); let rk = 0; const cols = M.length ? M[0].length : 0;
    for (let c = 0; c < cols && rk < M.length; c++) {
      let p = rk; while (p < M.length && M[p][c].n === 0) p++;
      if (p === M.length) continue;
      [M[rk], M[p]] = [M[p], M[rk]];
      for (let r = 0; r < M.length; r++) if (r !== rk && M[r][c].n !== 0) { const f = M[r][c].div(M[rk][c]); for (let k = c; k < cols; k++) M[r][k] = M[r][k].sub(f.mul(M[rk][k])); }
      rk++;
    }
    return rk;
  }
  // the dual face at a nondegenerate capacity: the three polyhedra, the strongest slacks as maxima over their vertices,
  // and the canonical point of cor:canonical (one flow per macroitem with divergence p_i - lambda_r w_i)
  function dualFace(inst, res){
    const F = regionFace(inst, res, res.Fm, 'le'), Hf = regionFace(inst, res, res.Hm, 'eq'), Z = regionFace(inst, res, res.Zm, 'ge');
    const n = res.n, b = res.b, maxOver = (face, f) => face.verts.reduce((m, a) => QMAX(m, f(a)), null);
    const strongest = new Array(n).fill(null);
    for (const i of Z.nodes) strongest[i] = maxOver(Z, a => Z.div(a, i).sub(b[i]));
    for (const i of F.nodes) strongest[i] = maxOver(F, a => b[i].sub(F.div(a, i)));
    // canonical flows: on each macroitem r a flow of divergence p_i - lambda_r w_i (same augmenting-path routine)
    const canon = new Map();
    res.macro.forEach(m => {
      const sub = {Hm: m.mask, n, AH: inst.arcs.filter(([i, j]) => (m.mask >> i & 1) && (m.mask >> j & 1)),
                   b: inst.p.map((p, i) => new Q(p).sub(m.ratio.mul(inst.w[i])))};
      const fl = flowOnH(inst, sub);
      fl.arcs.forEach((a, k) => canon.set(a.join(','), fl.alpha[k]));
    });
    return {F, H: Hf, Z, strongest, canon, dim: F.dim + Hf.dim + Z.dim};
  }

  return {uBrute, uPath, prefixAt, prefixMask, certify, closureOf, requirersOf, zFixed, flowOnH, sccs, split, regionFace, dualFace, bitsOf, popw};
})();
