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
  // summary of the campaign, as in Table 2 of the paper
  const cfg = [['BASE', 'Base', 'Gurobi alone'], ['UP', 'Up', 'ultimate pit'],
               ['KNOWN-H', 'KnownH', 'ultimate pit, closure-weight test, block pegging'],
               ['RC-H', 'RcH', 'canonical reduced costs, heuristic bound'], ['BEST-H', 'BestH', 'strongest reduced costs, heuristic bound'],
               ['BESTK-H', 'BestKH', 'ultimate pit, closure-weight test, strongest reduced costs'],
               ['KNOWN-S', 'KnownS', 'ultimate pit, closure-weight test, block pegging, strong bound'],
               ['RC-S', 'RcS', 'canonical reduced costs, strong bound'], ['BEST-S', 'BestS', 'strongest reduced costs, strong bound'],
               ['BESTK-S', 'BestKS', 'ultimate pit, closure-weight test, strongest reduced costs, strong bound']];
  document.querySelector('#summary tbody').innerHTML = cfg.map(([g, k, what]) =>
    (g === 'KNOWN-S' ? '<tr><td colspan="6" class="muted"><em>Strong bound, an idealised setting: given in the text of the paper, not in its Table 2</em></td></tr>' : '') +
    `<tr><td>${g === 'BESTK-H' ? '<b>' + what + '</b>' : what}</td><td class="num">${g === 'BASE' ? '–' : M['Fix' + k] + '%'}</td><td class="num">${g === 'BASE' ? '–' : M['Prep' + k] + ' s'}</td><td class="num">${M['Solved' + k]} / ${M.Runs}</td>` +
    `<td class="num">${M['Sgm' + k]} s</td><td class="num">${g === 'BASE' ? '–' : '×' + M['Speedup' + k]}</td></tr>`).join('');
  // the 50 cases, as in Table A.1 of the paper
  const cases = [];
  for (const m of D.mines) for (const c of m.cases) cases.push(Object.assign({mine: m.name, n: m.n, small: m.n < 10000}, c));
  const T = ['BASE', 'KNOWN-H', 'BESTK-H'];
  // bold, as in the paper: the configuration that solves the case with the most seeds and, among these, in the least time
  const rank = (c, g) => { const s = c.solved[g]; if (!s) return null; const v = c.time[g] !== null ? c.time[g] : (c.partial || {})[g]; return [-s, Math.round(10 * v)]; };
  const best = (c, g) => { const r = rank(c, g); if (r === null) return false;
    return T.every(h => { const q = rank(c, h); return q === null || r[0] < q[0] || (r[0] === q[0] && r[1] <= q[1]); }); };
  const tcell = g => c => { const v = c.time[g], p = (c.partial || {})[g];
    const s = v !== null ? fmt(v, 1) : p !== undefined ? fmt(p, 1) + (c.solved[g] === 2 ? '**' : '*') : null;
    return s === null ? t(null) : best(c, g) ? `<b>${s}</b>` : s; };
  const fcell = g => c => fmt(c.fixed[g], 1) + '%';
  sortable(document.getElementById('cases'), cases, [
    {label: 'Mine', get: c => c.mine, show: c => `<a href="viewer.html?mine=${c.mine}&alpha=${c.alpha}" style="text-decoration:underline">${NAME(c.mine)}</a>${c.small ? ' <span class="muted">†</span>' : ''}`},
    {label: '<span style="text-transform:none">α</span>', num: true, get: c => c.alpha},
    {label: 'Blocks', num: true, get: c => c.n, show: c => fmt(c.n)},
    {label: 'Fixed, UP', num: true, get: c => c.fixed.UP, show: fcell('UP')},
    {label: 'KNOWN', num: true, get: c => c.fixed['KNOWN-H'], show: fcell('KNOWN-H')},
    {label: 'BESTK', num: true, get: c => c.fixed['BESTK-H'], show: c => `<b>${fcell('BESTK-H')(c)}</b>`},
    {label: 'Gurobi alone (s)', num: true, get: c => c.time.BASE, show: tcell('BASE'), title: 'median of three seeds'},
    {label: 'KNOWN (s)', num: true, get: c => c.time['KNOWN-H'], show: tcell('KNOWN-H')},
    {label: 'BESTK (s)', num: true, get: c => c.time['BESTK-H'], show: tcell('BESTK-H')},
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
