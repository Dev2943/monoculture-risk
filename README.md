# Quantifying Monoculture Risk in AI-Driven Markets

**Live demo: [monoculture-risk.vercel.app](https://monoculture-risk.vercel.app/)**: run the agent-based market yourself, turn diversity down, and explore the 630-simulation experiment.

An agent-based simulation that gives computational teeth to one of the central claims in the CFA Institute's *Artificial Intelligence and the Future of Finance: A Framework for Structural Change* (Naqvi, 2026): **cognitive convergence / monoculture risk** — the thesis that as AI makes the same analytical approaches cheaply available across institutions, market participants converge on similar models, their actions correlate, and that correlation erodes the interpretive diversity markets rely on for stability.

The paper argues this conceptually. This project measures it.

---

## The question

The CFA framework warns (pp. 8, 12, 14) that "correlated analytical outputs compress the interpretive diversity that markets rely on for resilience," describing a "monoculture risk" in which shared analytical foundations create systemic vulnerability. That is a testable hypothesis. This project asks: **if you build a market and continuously reduce the diversity of participants' strategies, how — and how much — does systemic fragility rise?**

---

## The method

An **agent-based model**: rather than assume a price process, the price *emerges* from what a population of traders collectively does.

- **Agents** follow strategies — trend-following (momentum, which amplifies moves) or mean-reverting (contrarian, which dampens them). A healthy market has both; the mean-reverters absorb what the trend-followers push.
- **Price impact** — net order flow moves the price, which feeds back into the agents' next decisions. Crashes are emergent, not assumed.
- **A diversity knob** (∈ [0,1]) continuously converges the population: as it falls, a growing fraction of agents collapse onto a single consensus strategy *and* their idiosyncratic noise becomes increasingly correlated (a shared "model" shock). This operationalizes the paper's "cognitive convergence" along two channels at once — strategy and independence.

Fragility is measured, not assumed, via a composite index (normalized volatility, max drawdown, action synchronization, and tail frequency) — and cross-checked against each raw metric independently.

---

## The finding

![Fragility vs diversity](images/fig1_fragility.png)

Across 21 diversity levels × 30 independent runs each (630 simulations), **systemic fragility rises smoothly and monotonically as strategy diversity collapses — and the rise accelerates toward monoculture.** The effect is unambiguous and appears in every metric independently:

- **Max drawdown:** −2.7% (fully diverse) → −11.3% (monoculture) — crashes over 4× deeper
- **Action synchronization:** 53% → 99% of agents trading the same side at once
- **Volatility:** roughly doubles

**On the honest interpretation:** I explicitly tested whether the loss of stability is a *gradual* decline or a *sharp phase transition* (a flat-then-cliff collapse at a critical threshold). It is **not** a sharp phase transition in this model — the steepest local acceleration is only ~2× the average slope, not the 5–10× a true tipping point would show. The honest characterization is **accelerating fragility**: fragility rises continuously, and the marginal cost of losing diversity grows as you have less of it. *The last increments of diversity are the most valuable, and their loss is the most damaging.* That is a more defensible — and arguably more policy-relevant — claim than a forced tipping point.

### The mechanism

![Mechanism](images/fig2_mechanism.png)

The causal chain is visible: as diversity falls, agents converge on the same signal and their noise correlates, so **action synchronization climbs toward 100%** — and synchronized action removes the offsetting counterparty that absorbs shocks. A price dip that diverse mean-reverters would have bought into instead meets a wall of correlated selling. **Diversity isn't just desirable; it is the source of the stabilizing liquidity that keeps moves bounded.**

---

## Why it matters

This operationalizes the CFA paper's systemic-risk argument. If AI drives convergence on shared models and data (as the paper argues), the interpretive diversity that stabilizes markets erodes — and this simulation shows that erosion translates directly and continuously into fragility. Because the relationship accelerates, a market can degrade gradually while the *cost* of each further increment of convergence grows — the kind of accumulating, hard-to-unwind structural dependency the paper warns institutions against.

---

## What this is, and isn't

- **It is** a controlled demonstration that correlated strategies reduce market resilience, with the effect quantified, repeated, and cross-checked — giving an abstract institutional thesis a measurable mechanism.
- **It is not** a calibrated prediction of real markets. The absolute numbers (an 11% monoculture drawdown, a diversity value of 0.3) are properties of a stylized model, not forecasts. The transferable insight is the *qualitative mechanism* — diversity as the stabilizer, and fragility accelerating as it's lost — not any specific number.
- The strategy space is deliberately simple (two archetypes). Richer strategy sets, adaptive learning, and leverage/liquidation dynamics are natural extensions that would sharpen (and potentially, genuinely, create thresholds in) the result.

Reporting the finding this way — including that I looked for a dramatic phase transition and honestly did not find one — is the point. The result is trustworthy because it would have been reported either way.

---

## Structure

```
market.py       Layer 1 — agent-based market; diverse population = stable baseline
diversity.py    Layer 2 — the diversity knob; convergence made precise + measurable
experiment.py   Layer 3 — 21 x 30 sweep, fragility index, error bars, threshold test
```

```bash
pip install numpy matplotlib pytest
python3 market.py        # stable diverse baseline
python3 diversity.py     # coarse diversity sweep
python3 experiment.py    # full experiment (~1-2 min, 630 simulations)
```

---

## Reference

Naqvi, M. (2026). *Artificial Intelligence and the Future of Finance: A Framework for Structural Change.* CFA Institute Research and Policy Center. The "cognitive convergence" and "monoculture risk" concepts this project operationalizes appear on pp. 8, 12, and 14.

## Interactive explainer

Live at **[monoculture-risk.vercel.app](https://monoculture-risk.vercel.app/)**. `site/` is a static web page that explains this project interactively, with the core calculations ported to JavaScript and checked against the Python/Excel outputs. Run it locally with `cd site && python3 -m http.server 8000`; `vercel.json` deploys it as a static site.
