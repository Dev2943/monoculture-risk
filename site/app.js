import { $, fmt, pct, slider, seg, chart, legend, setStatus } from './kit.js';
import { buildPopulation, Market } from './market.js';

const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const STEPS = 800;
let popSeed = 1, mkSeed = 42, live = null, raf = 0;

// ───────── live market ─────────
const DIV = slider('div', { fmt: (v) => `${v.toFixed(2)} · ${Math.round((1 - v) * 100)}% clones`, onInput: () => reset() });
$('crowd').innerHTML = '<i></i>'.repeat(200);
const dots = [...$('crowd').children];
function reset() {
  cancelAnimationFrame(raf);
  live = new Market(buildPopulation(DIV.get(), 200, popSeed), { seed: mkSeed });
  dots.forEach((d, i) => { d.className = live.agents[i].consensus ? 'c' : ''; });
  draw(true);
  $('play').textContent = 'Run 800 steps';
}
function draw(full) {
  const P = live.prices, xs = P.map((_, k) => k), m = live.metrics();
  chart($('price-chart'), {
    title: 'Market price', x: { min: 0, max: STEPS, label: 'step', fmt: (v) => fmt(v) }, y: { min: Math.min(85, ...P), max: Math.max(115, ...P), fmt: (v) => v.toFixed(0) },
    series: [{ x: xs, y: P, color: 'var(--ice)', width: 1.8 }], hlines: [{ y: 100, color: 'var(--line-2)' }],
  });
  $('price-cap').textContent = `${P[P.length - 1].toFixed(2)} after ${P.length - 1} steps`;
  if (live.sync.length) {
    const o = live.orders; dots.forEach((d, i) => { d.className = (o[i] > 0 ? 'b' : o[i] < 0 ? 's' : '') + (live.agents[i].consensus ? ' c' : ''); });
    const sNow = live.sync[live.sync.length - 1];
    $('sync-text').textContent = `On the same side now: ${pct(sNow, 0)}`; $('sync-bar').style.width = `${sNow * 100}%`;
  }
  $('step-text').textContent = `step ${P.length - 1}`;
  $('live-kpis').innerHTML = `
    <div><dt>Worst drawdown</dt><dd>${pct(-m.dd, 1)}</dd><span>peak to trough</span></div>
    <div><dt>Volatility</dt><dd>${pct(m.vol, 3)}</dd><span>per step</span></div>
    <div><dt>Acting together</dt><dd>${pct(m.sync, 0)}</dd><span>average, same side</span></div>`;
}
function play() {
  if (live.prices.length > STEPS) reset();
  if (reduce) { while (live.prices.length <= STEPS) live.step(); draw(); return; }
  $('play').textContent = 'Running…';
  const tick = () => {
    for (let k = 0; k < 5 && live.prices.length <= STEPS; k++) live.step();
    draw();
    if (live.prices.length <= STEPS) raf = requestAnimationFrame(tick); else $('play').textContent = 'Run again';
  };
  raf = requestAnimationFrame(tick);
}
$('play').addEventListener('click', play);
$('reseed').addEventListener('click', () => { popSeed++; mkSeed++; reset(); play(); });

// ───────── comparison ─────────
let cmpSeed = 7;
function compare() {
  const levels = [[1, 'Diverse (1.0)', 'var(--up)'], [0.5, 'Half converged (0.5)', 'var(--amber)'], [0, 'Monoculture (0.0)', 'var(--dn)']];
  const runs = levels.map(([d]) => { const m = new Market(buildPopulation(d, 200, 3), { seed: cmpSeed }); for (let t = 0; t < STEPS; t++) m.step(); return m; });
  const xs = runs[0].prices.map((_, k) => k);
  chart($('cmp-chart'), {
    title: 'Three markets, same outside shocks', x: { label: 'step', fmt: (v) => fmt(v) }, y: { fmt: (v) => v.toFixed(0) },
    series: runs.map((m, k) => ({ x: xs, y: m.prices, color: levels[k][2], width: k === 2 ? 2.2 : 1.6 })),
    hlines: [{ y: 100, color: 'var(--line-2)' }],
    hover: (x) => { const k = Math.max(0, Math.min(STEPS, Math.round(x))); return { x: k, html: `step ${k} · ${runs.map((m, j) => `<b style="color:${levels[j][2]}">${m.prices[k].toFixed(1)}</b>`).join(' · ')}` }; },
  });
  $('cmp-legend').innerHTML = legend(levels.map(([, n, c]) => [c, n]));
  $('cmp-table').innerHTML = `<thead><tr><th>Market</th><th>Worst drawdown</th><th>Volatility / step</th><th>Acting together</th></tr></thead><tbody>${runs.map((m, k) => { const x = m.metrics(); return `<tr><td>${levels[k][1]}</td><td>${pct(-x.dd, 1)}</td><td>${pct(x.vol, 3)}</td><td>${pct(x.sync, 0)}</td></tr>`; }).join('')}</tbody>`;
}
$('cmp-run').addEventListener('click', () => { cmpSeed++; compare(); });

// ───────── saved experiment ─────────
let exp = null, metric = 'max_dd';
seg('metric', (v) => { metric = v; drawMetric(); });
function drawExperiment() {
  const d = exp.diversities, m = exp.index_mean, s = exp.index_std;
  chart($('frag-chart'), {
    title: 'Fragility index against diversity', x: { min: 0, max: 1, label: 'diversity (1 = fully diverse)', fmt: (v) => v.toFixed(1) }, y: { min: -0.1, max: 1.3, fmt: (v) => v.toFixed(1) },
    series: [{ type: 'band', x: d, y: m.map((v, k) => v + s[k]), y0: m.map((v, k) => v - s[k]), color: 'var(--dn)', opacity: 0.15 }, { x: d, y: m, color: 'var(--dn)', width: 2.4 }, { type: 'dots', x: d, y: m, color: 'var(--dn)', r: 3 }],
    hover: (x) => { let k = 0; d.forEach((v, j) => { if (Math.abs(v - x) < Math.abs(d[k] - x)) k = j; }); return { x: d[k], html: `diversity <b>${d[k].toFixed(2)}</b> · fragility <b>${m[k].toFixed(3)}</b> ± ${s[k].toFixed(3)}` }; },
  });
  $('frag-legend').innerHTML = legend([['var(--dn)', 'composite fragility (0 = diverse baseline, 1 = monoculture)']]);
  // tipping-point test, as experiment.py's find_threshold
  const slopes = []; for (let k = 0; k < d.length - 1; k++) slopes.push(Math.abs((m[k + 1] - m[k]) / (d[k + 1] - d[k])));
  const interior = slopes.slice(0, -1), steep = interior.indexOf(Math.max(...interior)), avg = Math.abs((m[m.length - 1] - m[0]) / (d[d.length - 1] - d[0]));
  $('slope-ratio').textContent = `${(interior[steep] / avg).toFixed(1)}×`;
  const mids = slopes.map((_, k) => (d[k] + d[k + 1]) / 2);
  chart($('slope-chart'), {
    title: 'Local slope of fragility between diversity levels', h: 220, x: { min: 0, max: 1, label: 'diversity', fmt: (v) => v.toFixed(1) }, y: { min: 0, max: Math.max(avg * 5.6, ...slopes) * 1.05, fmt: (v) => v.toFixed(1) },
    series: [{ type: 'bars', x: mids, y: slopes, color: slopes.map((_, k) => (k === steep ? 'var(--amber)' : k === slopes.length - 1 ? 'rgba(255,255,255,.15)' : 'rgba(191,227,255,.45)')), gap: 0.8 }],
    hlines: [{ y: avg, color: 'var(--ink-2)', label: 'average slope' }, { y: avg * 5, color: 'var(--dn)', label: '5× average: what a tipping point would need' }],
  });
}
function drawMetric() {
  const d = exp.diversities, y = exp[metric];
  const f = metric === 'vol' ? (v) => pct(v, 2) : (v) => pct(v, 0);
  chart($('metric-chart'), {
    title: 'Raw fragility metric against diversity', x: { min: 0, max: 1, label: 'diversity', fmt: (v) => v.toFixed(1) }, y: { min: 0, fmt: f },
    series: [{ type: 'area', x: d, y, color: metric === 'sync' ? 'var(--amber)' : metric === 'vol' ? 'var(--violet)' : 'var(--dn)', opacity: 0.12 }, { type: 'dots', x: d, y, color: 'var(--ink)', r: 2.5 }],
    hover: (x) => { let k = 0; d.forEach((v, j) => { if (Math.abs(v - x) < Math.abs(d[k] - x)) k = j; }); return { x: d[k], html: `diversity <b>${d[k].toFixed(2)}</b> · <b>${f(y[k])}</b>` }; },
  });
}

(async () => {
  try {
    reset(); compare();
    exp = await (await fetch('experiment.json')).json();
    drawExperiment(); drawMetric();
    setStatus('Market running in your browser · same rules as the Python model');
    const io = new IntersectionObserver((es) => { if (es[0].isIntersecting) { io.disconnect(); play(); } }, { threshold: 0.4 });
    io.observe($('price-chart'));
  } catch (e) { console.error(e); setStatus('Something went wrong starting the market.', false); }
})();
