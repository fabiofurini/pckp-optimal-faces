// Mine cards: on the home page (#cards, the eight large mines) and on the gallery page (#gallery, all ten).
'use strict';
function mineCard(m, full){
  const a = document.createElement('a'); a.className = 'card'; a.href = 'viewer.html?mine=' + encodeURIComponent(m.name);
  const proven = m.cases.filter(c => c.proven).length;
  a.innerHTML = `<div class="card-top"><strong></strong><span>${fmt(m.n)} blocks</span></div><canvas class="pit" aria-hidden="true"></canvas>` +
    (full ? `<div class="vals"><b>macroitems</b><span></span><span class="v">${fmt(m.k)}</span>` +
            `<b>prerequisites</b><span></span><span class="v">${fmt(m.m)}</span>` +
            `<b>solutions</b><span></span><span class="v">${m.cases.length} · ${proven} proven</span></div>` : '') +
    `<div class="card-bottom"><span>${fmt(m.k)} macroitems</span><span>→</span></div>`;
  a.querySelector('strong').textContent = NAME(m.name);
  return a;
}
document.addEventListener('DOMContentLoaded', () => {
  const mines = (D.mines || []).slice().sort((a, b) => b.n - a.n);
  const home = document.getElementById('cards'), all = document.getElementById('gallery');
  const draw = [];
  if (home) for (const m of mines.slice(0, 8)) { const c = mineCard(m, false); home.appendChild(c); draw.push([c, m]); }
  if (all) for (const m of mines) { const c = mineCard(m, true); all.appendChild(c); draw.push([c, m]); }
  requestAnimationFrame(() => draw.forEach(([c, m]) => drawThumb(c.querySelector('canvas'), m)));
});
