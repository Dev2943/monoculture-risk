// Port of market.py + diversity.py: agents decide from recent prices, net flow moves the price.
import { rng as makeRng } from './kit.js';

const CONSENSUS = { type: 'trend', aggr: 1.0, lookback: 10, anchor: null };

export function buildPopulation(diversity, nAgents = 200, seed = 1) {
  const r = makeRng(seed * 7919 + 13), nCons = Math.round((1 - diversity) * nAgents), shared = 1 - diversity, agents = [];
  for (let i = 0; i < nAgents; i++) {
    const own = makeRng(seed + i + 1 + 1000 * seed);
    if (i < nCons) { agents.push({ ...CONSENSUS, shared, own, consensus: true }); continue; }
    const type = i % 2 === 0 ? 'trend' : 'mean_revert';
    const aggr = 0.5 + r.u(), lookback = 3 + Math.floor(r.u() * 27), anchor = type === 'mean_revert' ? 100 * (0.9 + 0.2 * r.u()) : null;
    agents.push({ type, aggr, lookback, anchor, shared, own, consensus: false });
  }
  return agents;
}

export class Market {
  constructor(agents, { price = 100, depth = 50, impact = 1, seed = 42 } = {}) {
    this.agents = agents; this.prices = [price]; this.depth = depth; this.impact = impact; this.r = makeRng(seed); this.orders = new Float64Array(agents.length); this.sync = [];
  }
  decide(a, sharedNoise) {
    const P = this.prices; if (P.length <= a.lookback) return 0;
    const last = P[P.length - 1], first = P[P.length - a.lookback];
    let signal;
    if (a.type === 'trend') signal = (last - first) / first;
    else { let anchor = a.anchor; if (anchor === null) { anchor = 0; for (let k = P.length - a.lookback; k < P.length; k++) anchor += P[k]; anchor /= a.lookback; } signal = (anchor - last) / anchor; }
    const noise = a.shared * sharedNoise + (1 - a.shared) * a.own.n() * 0.05;
    return a.aggr * (signal + noise);
  }
  step() {
    const shared = this.r.n() * 0.05; let net = 0, buy = 0, sell = 0;
    for (let i = 0; i < this.agents.length; i++) { const o = this.decide(this.agents[i], shared); this.orders[i] = o; net += o; if (o > 0) buy++; else if (o < 0) sell++; }
    const p = this.prices[this.prices.length - 1], exo = this.r.n() * 0.001 * p;
    this.prices.push(Math.max(p * (1 + this.impact * net / this.depth / 100) + exo, 0.01));
    this.sync.push(buy + sell > 0 ? Math.max(buy, sell) / (buy + sell) : 0.5);
  }
  metrics() {
    const P = this.prices, ret = []; for (let k = 1; k < P.length; k++) ret.push((P[k] - P[k - 1]) / P[k - 1]);
    const m = ret.reduce((a, b) => a + b, 0) / ret.length, vol = Math.sqrt(ret.reduce((a, b) => a + (b - m) ** 2, 0) / ret.length);
    let peak = P[0], dd = 0; for (const p of P) { peak = Math.max(peak, p); dd = Math.min(dd, (p - peak) / peak); }
    const sync = this.sync.length ? this.sync.reduce((a, b) => a + b, 0) / this.sync.length : 0.5;
    return { vol, dd, sync, maxSync: Math.max(...this.sync, 0.5) };
  }
}
