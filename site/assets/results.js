// Results page: sortable tables built from site-data.js (the raw results of the paper).
'use strict';
function sortable(table, rows, cols, initial){
  const thead = table.querySelector('thead'), tbody = table.querySelector('tbody');
  thead.innerHTML = '<tr>' + cols.map((c, i) => `<th class="sort${c.num ? ' num' : ''}" data-i="${i}" title="${c.title || ''}">${c.label}</th>`).join('') + '</tr>';
  let key = initial === undefined ? -1 : initial, dir = 1;
  function draw(){
    const R = rows.slice();
    if (key >= 0) { const k = cols[key].sort || cols[key].get; R.sort((a, b) => { const x = k(a), y = k(b); return (x === y ? 0 : x === null ? 1 : y === null ? -1 : x < y ? -1 : 1) * (x === null || y === null ? 1 : dir); }); }
    tbody.innerHTML = R.map(r => '<tr>' + cols.map(c => `<td class="${c.num ? 'num' : ''}">${c.show ? c.show(r) : c.get(r)}</td>`).join('') + '</tr>').join('');
  }
  thead.addEventListener('click', e => { const th = e.target.closest('th'); if (!th) return; const i = Number(th.dataset.i); dir = key === i ? -dir : 1; key = i; draw(); });
  draw();
}
document.addEventListener('DOMContentLoaded', () => {
  const t = (x, d = 1) => x === null || x === undefined ? '<span class="muted">not solved</span>' : fmt(x, d);
  // summary of the campaign, as in Table 1 of the paper
  const cfg = [['BASE', 'Base', 'Gurobi alone'], ['RC-H', 'RcH', 'canonical reduced costs, heuristic bound'], ['BEST-H', 'BestH', 'strongest reduced costs, heuristic bound'],
               ['RC-S', 'RcS', 'canonical reduced costs, strong bound'], ['BEST-S', 'BestS', 'strongest reduced costs, strong bound']];
  document.querySelector('#summary tbody').innerHTML = cfg.map(([g, k, what]) =>
    `<tr><td>${what}</td><td class="num">${g === 'BASE' ? '–' : M['gu' + k + 'Fixed'] + '%'}</td><td class="num">${g === 'BASE' ? '–' : M['gu' + k + 'Prep'] + ' s'}</td><td class="num">${M['gu' + k + 'Solved']} / ${M.guRuns}</td>` +
    `<td class="num">${M['gu' + k + 'Sgm']} s</td><td class="num">${g === 'BASE' ? '–' : '×' + M['gu' + k + 'Speedup']}</td></tr>`).join('');
  // the 50 cases
  const cases = [];
  for (const m of D.mines) for (const c of m.cases) cases.push(Object.assign({mine: m.name, n: m.n, small: m.n < 10000}, c));
  const fastest = c => { const v = ['BASE', 'RC-H', 'BEST-H'].map(g => c.time[g]).filter(x => x !== null); return v.length ? Math.min(...v) : null; };
  const tcell = g => c => { const v = c.time[g]; return v !== null && v === fastest(c) ? `<b>${fmt(v, 1)}</b>` : t(v); };
  sortable(document.getElementById('cases'), cases, [
    {label: 'Mine', get: c => c.mine, show: c => `<a href="viewer.html?mine=${c.mine}&alpha=${c.alpha}" style="text-decoration:underline">${NAME(c.mine)}</a>${c.small ? ' <span class="muted">*</span>' : ''}`},
    {label: '<span style="text-transform:none">α</span>', num: true, get: c => c.alpha},
    {label: 'Blocks', num: true, get: c => c.n, show: c => fmt(c.n)},
    {label: 'Fixed, canonical', num: true, get: c => c.fixed['RC-H'], show: c => fmt(c.fixed['RC-H'], 1) + '%'},
    {label: 'Fixed, strongest', num: true, get: c => c.fixed['BEST-H'], show: c => fmt(c.fixed['BEST-H'], 1) + '%'},
    {label: 'Gurobi alone (s)', num: true, get: c => c.time.BASE, show: tcell('BASE'), title: 'median of three seeds'},
    {label: 'canonical (s)', num: true, get: c => c.time['RC-H'], show: tcell('RC-H')},
    {label: 'strongest (s)', num: true, get: c => c.time['BEST-H'], show: tcell('BEST-H')},
    {label: 'Gap', num: true, get: c => c.gap, show: c => fmt(c.gap, 3) + '%', title: 'between the best fractional value and the best integer plan'},
    {label: 'Best plan', get: c => c.proven ? 0 : 1, show: c => c.proven ? '<span class="st optimal">proven</span>' : '<span class="st best">best found</span>'},
  ]);
  // benchmark
  sortable(document.getElementById('bench'), D.benchmark, [
    {label: 'Instance', get: r => r.name}, {label: 'Family', get: r => r.family},
    {label: 'n', num: true, get: r => r.n, show: r => fmt(r.n)}, {label: 'Arcs', num: true, get: r => r.m, show: r => fmt(r.m)},
    {label: 'Macroitems', num: true, get: r => r.k, show: r => fmt(r.k)},
    {label: 'Dual face dim.', num: true, get: r => r.dimDual, show: r => fmt(r.dimDual)},
    {label: 'Gap', num: true, get: r => r.gap, show: r => fmt(r.gap, 1) + '%'},
    {label: 'Fixed, HiGHS dual', num: true, get: r => r.solver, show: r => fmt(r.solver, 1) + '%'},
    {label: 'canonical', num: true, get: r => r.canonical, show: r => fmt(r.canonical, 1) + '%'},
    {label: 'strongest', num: true, get: r => r.best, show: r => `<b>${fmt(r.best, 1)}%</b>`},
    {label: 'strongest, heuristic bound', num: true, get: r => r.bestHeur, show: r => fmt(r.bestHeur, 1) + '%'},
  ]);
  // forests
  const OR = {in: 'in-forest', out: 'out-forest', mixed: 'mixed'}, PR = {unc: 'uncorrelated', signs: 'mixed signs', ties: 'with ties'};
  sortable(document.getElementById('forests'), D.forests, [
    {label: 'Forest', get: r => OR[r.orient]}, {label: 'Profits', get: r => PR[r.profits]},
    {label: 'Gap LP', num: true, get: r => r.gapLp, show: r => fmt(r.gapLp, 2) + '%'},
    {label: 'Gap heur.', num: true, get: r => r.gapHeur, show: r => fmt(r.gapHeur, 2) + '%'},
    {label: 'Z: HiGHS dual', num: true, get: r => r.zSolver, show: r => fmt(r.zSolver, 1) + '%'},
    {label: 'Z: strongest', num: true, get: r => r.zBest, show: r => `<b>${fmt(r.zBest, 1)}%</b>`},
    {label: 'F: HiGHS dual', num: true, get: r => r.fSolver, show: r => fmt(r.fSolver, 1) + '%'},
    {label: 'F: strongest', num: true, get: r => r.fBest, show: r => `<b>${fmt(r.fBest, 1)}%</b>`},
    {label: 'k<sub>0</sub> &gt; 1', num: true, get: r => r.multi, show: r => fmt(r.multi, 0) + '%'},
    {label: 'No critical class', num: true, get: r => r.noCrit, show: r => fmt(r.noCrit, 0) + '%'},
  ]);
});
