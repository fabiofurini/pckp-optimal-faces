// Shared by all pages: mobile menu, numbers of the paper, links, decoding of the mine data.
(() => {
  const b = document.querySelector('.menu-toggle'), nav = document.querySelector('.site-header nav');
  if (b && nav) b.addEventListener('click', () => { const o = nav.classList.toggle('open'); b.setAttribute('aria-expanded', o); });
})();
const fmt = (x, d) => d === undefined ? Number(x).toLocaleString('en-US') : Number(x).toLocaleString('en-US', {minimumFractionDigits: d, maximumFractionDigits: d});
const D = window.PCKP || {};
const M = D.macros || {};
// Elements with data-n="name" show the macro \name of the paper (the same generated value as in the PDF);
// a few derived numbers are added here.
(() => {
  const mines = D.mines || [];
  const n = Object.assign({}, M, {
    mines: mines.length,
    largeMines: mines.filter(m => m.n > 10000).length,
    blocks: fmt(mines.reduce((s, m) => s + m.n, 0)),
    arcs: fmt(mines.reduce((s, m) => s + m.m, 0)),
    macroitems: fmt(mines.reduce((s, m) => s + m.k, 0)),
    solutions: mines.reduce((s, m) => s + m.cases.length, 0),
    proven: mines.reduce((s, m) => s + m.cases.filter(c => c.proven).length, 0),
  });
  document.querySelectorAll('[data-n]').forEach(el => { const k = el.dataset.n; if (k in n) el.textContent = n[k]; });
})();
// Paper link (data/links.js): shown when it exists.
(() => {
  const L = window.PCKP_LINKS || {};
  document.querySelectorAll('[data-link]').forEach(el => {
    const url = L[el.dataset.link]; if (!url) return;
    const a = document.createElement('a'); a.href = url; a.textContent = (el.dataset.link === 'paper' && L.paperLabel) || url;
    a.style.textDecoration = 'underline'; a.style.color = 'var(--red)'; el.replaceChildren(a);
  });
})();
function b64bytes(s){
  const bin = atob(s), u = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
  return u;
}
const NAME = n => n.replace(/_/g, ' ');
// Colour of macroitem r (0-based) of a mine with q positive macroitems: the first ones, the richest, are dark
// red; then ochre and sand; macroitems that are never worth digging are grey.
function macroColour(r, q){
  if (r >= q) return [205, 202, 192];
  const t = q > 1 ? r / (q - 1) : 0;
  const stops = [[0, [130, 28, 52]], [0.35, [196, 84, 70]], [0.65, [205, 150, 60]], [1, [236, 222, 186]]];
  for (let i = 1; i < stops.length; i++) if (t <= stops[i][0]) {
    const [a, ca] = stops[i - 1], [b, cb] = stops[i], u = (t - a) / (b - a);
    return ca.map((v, j) => Math.round(v + u * (cb[j] - v)));
  }
  return stops[stops.length - 1][1];
}
// Isometric drawing of a height map: column (x, y) of the model rises to top[y*X+x] (0: no block); after digging,
// the terrain stands at floor[y*X+x] <= top.  tint(x, y) may return an [r,g,b] colour for the top face of a column
// (used for the split macroitem).  rot in 0..3 turns the mine by quarter turns.
function drawHeights(canvas, X, Y, top, floor, opt = {}){
  const rot = opt.rot || 0, tint = opt.tint;
  const dpr = window.devicePixelRatio || 1, Wc = canvas.clientWidth || 260, Hc = canvas.clientHeight || Math.round(Wc * 0.75);
  canvas.width = Math.round(Wc * dpr); canvas.height = Math.round(Hc * dpr);
  const g = canvas.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, Wc, Hc);
  const A = rot % 2 ? Y : X, B = rot % 2 ? X : Y;            // sizes after the rotation
  const at = (a, b) => {                                      // rotated coordinates -> index in the map
    const [x, y] = rot === 0 ? [a, b] : rot === 1 ? [b, Y - 1 - a] : rot === 2 ? [X - 1 - a, Y - 1 - b] : [X - 1 - b, a];
    return [x, y, y * X + x];
  };
  let zmax = 1; for (let i = 0; i < top.length; i++) if (top[i] > zmax) zmax = top[i];
  const span = A + B, k = Math.min(0.32, span / 4 / zmax);            // block height = k * s on the screen
  const s = 0.94 * Math.min(2 * Wc / span, Hc / (span / 4 + zmax * k)), hz = k * s;
  const ox = Wc / 2 - (A - B) * s / 4, oy = (Hc - (span * s / 4 + zmax * hz)) / 2 + zmax * hz;
  const face = (c, f) => `rgb(${Math.round(c[0] * f)},${Math.round(c[1] * f)},${Math.round(c[2] * f)})`;
  for (let d = 0; d < A + B - 1; d++) for (let a = Math.max(0, d - B + 1); a <= Math.min(d, A - 1); a++) {
    const b = d - a, [x, y, i] = at(a, b), t = top[i]; if (!t) continue;
    const h = floor[i], dug = h < t;
    const sx = ox + (a - b) * s / 2, sy = oy + (a + b) * s / 4 - h * hz, hp = h * hz;
    let c = dug ? [168, 92, 78] : [226, 214, 186];
    const shade = 0.62 + 0.38 * h / zmax;
    const tc = tint && tint(x, y); if (tc) c = tc;
    g.fillStyle = face(c, 0.72 * shade);
    g.beginPath(); g.moveTo(sx - s / 2, sy + s / 4); g.lineTo(sx, sy + s / 2); g.lineTo(sx, sy + s / 2 + hp); g.lineTo(sx - s / 2, sy + s / 4 + hp); g.closePath(); g.fill();
    g.fillStyle = face(c, 0.84 * shade);
    g.beginPath(); g.moveTo(sx, sy + s / 2); g.lineTo(sx + s / 2, sy + s / 4); g.lineTo(sx + s / 2, sy + s / 4 + hp); g.lineTo(sx, sy + s / 2 + hp); g.closePath(); g.fill();
    g.fillStyle = face(c, shade);
    g.beginPath(); g.moveTo(sx, sy); g.lineTo(sx + s / 2, sy + s / 4); g.lineTo(sx, sy + s / 2); g.lineTo(sx - s / 2, sy + s / 4); g.closePath(); g.fill();
  }
}
// Thumbnail of a mine (gallery cards): the terrain after digging its best pit at alpha = 0.25.
function drawThumb(canvas, m){
  const [X, Y] = m.dims, raw = b64bytes(m.thumb);
  drawHeights(canvas, X, Y, raw.subarray(0, X * Y), raw.subarray(X * Y), {rot: 0});
}
