// Exact computations on a small PCKP instance (up to about 14 items), by enumeration of the closures, in rational
// arithmetic.  Notation of the paper: items 0..n-1 (shown as 1..n), profits p, positive weights w, arcs [i, j]
// meaning that j is a prerequisite of i (x_i <= x_j).  Everything here follows the statements of the paper:
// canonical sequence (recursive maximum-ratio extraction), LP solution x^c, regions F, H, Z, optimal faces and the
// strongest reduced costs s*, mu* of Proposition 4.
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
  const res = {n, macro, k, q, W, P, rOf, closed};

  // integer optimum: the best closed set within the capacity
  let zip = -Infinity, ipSet = 0;
  for (const C of closed) if (cap.cmp(sum(C, w)) >= 0) { const v = sum(C, p); if (v > zip) { zip = v; ipSet = C; } }
  res.zip = zip; res.ipSet = ipSet;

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
  if (res.degenerate) return res;

  const lam = res.lam, b = Array.from({length: n}, (_, i) => new Q(p[i]).sub(lam.mul(w[i])));
  const bsum = m => { let s = ZERO; for (let i = 0; i < n; i++) if (m >> i & 1) s = s.add(b[i]); return s; };
  // tight subsets of H : relatively closed L, with M_{h-1} u L closed, and b(L) = 0
  const tight = [];
  for (let L = Hm; ; L = (L - 1) & Hm) { if (closedIn(Fm | L, full) && bsum(L).n === 0) tight.push(L); if (L === 0) break; }
  const sig = i => tight.map(L => L >> i & 1).join('');
  const cls = new Map(); for (const i of macro[h - 1].items) { const s = sig(i); if (!cls.has(s)) cls.set(s, []); cls.get(s).push(i); }
  res.classes = [...cls.values()]; res.k0 = res.classes.length; res.dimPrimal = res.k0 - 1;
  // dual face (Theorem 6): |A(F)| + |A(Z)| + |A(H) \ E0| - |H| + kappa(H0)
  const inside = (m, a) => (m >> a[0] & 1) && (m >> a[1] & 1);
  const AF = arcs.filter(a => inside(Fm, a)).length, AZ = arcs.filter(a => inside(Zm, a)).length;
  const AH = arcs.filter(a => inside(Hm, a));
  const E0 = AH.filter(([i, j]) => tight.some(L => (L >> j & 1) && !(L >> i & 1)));
  const H0 = AH.filter(a => !E0.includes(a));
  const par = Array.from({length: n}, (_, i) => i), find = i => par[i] === i ? i : (par[i] = find(par[i]));
  for (const [i, j] of H0) par[find(i)] = find(j);
  const kappa = new Set(macro[h - 1].items.map(find)).size;
  res.dimDual = AF + AZ + H0.length - macro[h - 1].items.length + kappa;
  // reduced costs: canonical dual optimum and the strongest over the dual face (Proposition 4)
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
