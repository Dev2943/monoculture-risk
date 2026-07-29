"""
Monoculture Risk Project — Layer 2: The Diversity Knob.

Introduces a single parameter `diversity` in [0,1] that continuously turns the
agent population from fully heterogeneous (stable baseline) to full monoculture
(everyone runs the same consensus strategy with correlated noise).

Convergence hits two channels at once, exactly as the CFA paper describes:
  1. Strategy convergence — a growing fraction of agents become clones of one
     consensus strategy (same type, lookback, anchor)
  2. Noise correlation — their idiosyncratic component is increasingly driven by
     a SHARED random draw instead of independent draws

We also MEASURE convergence directly (action synchronization) rather than
assuming the knob worked.

Complete working implementation — read it, run it, understand it.

Run with: python3 diversity.py   (requires market.py in the same folder)
"""

import numpy as np
from market import Agent, Market, summarize


# ============================================================
# CONSENSUS-AWARE AGENT
# ============================================================
class ConvergentAgent(Agent):
    """An agent that can be a consensus-follower with partially shared noise.

    shared_weight in [0,1]: how much of this agent's idiosyncratic noise comes
    from a SHARED draw (correlated with all other converged agents) vs. its own
    independent draw. shared_weight=0 -> fully independent (diverse);
    shared_weight=1 -> fully correlated (monoculture).
    """
    def __init__(self, strategy_type, aggressiveness, lookback, anchor=None,
                 rng=None, shared_weight=0.0):
        super().__init__(strategy_type, aggressiveness, lookback, anchor, rng)
        self.shared_weight = shared_weight

    def decide(self, prices, shared_noise=0.0):
        if len(prices) <= self.lookback:
            return 0.0
        recent = prices[-self.lookback:]
        if self.strategy_type == "trend":
            signal = (recent[-1] - recent[0]) / recent[0]
        else:
            anchor = self.anchor if self.anchor is not None else np.mean(recent)
            signal = (anchor - recent[-1]) / anchor
        # noise is a blend of a shared (correlated) draw and an independent one
        own_noise = self.rng.normal(0, 0.05)
        noise = self.shared_weight * shared_noise + (1 - self.shared_weight) * own_noise
        return self.aggressiveness * (signal + noise)


# ============================================================
# CONVERGENT MARKET (passes a shared noise draw each step)
# ============================================================
class ConvergentMarket(Market):
    """Market that generates one shared noise draw per step and passes it to
    agents, so their correlated component moves together."""

    def step(self):
        shared_noise = self.rng.normal(0, 0.05)     # the common 'model' shock
        orders = np.array([a.decide(self.prices, shared_noise) for a in self.agents])
        net_demand = orders.sum()
        self.net_flows.append(net_demand)
        # record how synchronized the agents were this step
        self._last_orders = orders
        exo = self.rng.normal(0, 0.001) * self.price
        pct_move = self.impact * net_demand / self.depth / 100.0
        self.price = max(self.price * (1 + pct_move) + exo, 0.01)
        self.prices.append(self.price)
        return self.price

    def run_with_sync(self, n_steps):
        """Run and also record action synchronization each step."""
        sync = []
        for _ in range(n_steps):
            self.step()
            orders = self._last_orders
            # fraction of agents on the majority side (buy vs sell)
            n_buy = (orders > 0).sum()
            n_sell = (orders < 0).sum()
            total = n_buy + n_sell
            majority_frac = max(n_buy, n_sell) / total if total > 0 else 0.5
            sync.append(majority_frac)
        return np.array(self.prices), np.array(sync)


# ============================================================
# POPULATION BUILDER WITH THE DIVERSITY KNOB
# ============================================================
# One fixed "consensus" strategy that converged agents collapse onto.
CONSENSUS = {"strategy_type": "trend", "aggressiveness": 1.0,
             "lookback": 10, "anchor": None}


def build_population(diversity, n_agents=200, seed=1):
    """Build a population at a given diversity level in [0,1].

    diversity=1.0 -> fully heterogeneous (mixed strategies, varied params,
                     independent noise). The stable baseline.
    diversity=0.0 -> full monoculture (all consensus strategy, fully shared noise).

    As diversity falls, a growing FRACTION of agents are replaced by consensus
    clones, and ALL agents' shared-noise weight rises (noise correlates).
    """
    rng = np.random.default_rng(seed)
    n_consensus = int(round((1 - diversity) * n_agents))   # how many are clones
    shared_weight = 1 - diversity                          # how correlated the noise

    agents = []
    for i in range(n_agents):
        if i < n_consensus:
            # a consensus clone
            a = ConvergentAgent(CONSENSUS["strategy_type"], CONSENSUS["aggressiveness"],
                                CONSENSUS["lookback"], CONSENSUS["anchor"],
                                rng=np.random.default_rng(seed + i + 1),
                                shared_weight=shared_weight)
        else:
            # a heterogeneous agent (the surviving diversity)
            stype = "trend" if i % 2 == 0 else "mean_revert"
            aggr = rng.uniform(0.5, 1.5)
            lookback = int(rng.integers(3, 30))
            anchor = 100.0 * rng.uniform(0.9, 1.1) if stype == "mean_revert" else None
            a = ConvergentAgent(stype, aggr, lookback, anchor,
                                rng=np.random.default_rng(seed + i + 1),
                                shared_weight=shared_weight)
        agents.append(a)
    return agents


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    print("=" * 68)
    print("LAYER 2 — THE DIVERSITY KNOB")
    print("=" * 68)
    print("Sweeping diversity from 1.0 (heterogeneous) to 0.0 (monoculture).")
    print("Watch volatility, drawdown, and action synchronization move together.\n")

    print(f"  {'Diversity':>10}{'Consensus%':>12}{'Vol/step':>11}"
          f"{'MaxDD':>9}{'AvgSync':>10}{'MaxSync':>9}")
    for diversity in [1.0, 0.8, 0.6, 0.4, 0.2, 0.0]:
        agents = build_population(diversity, n_agents=200)
        n_consensus = sum(1 for i in range(len(agents))
                          if i < int(round((1-diversity)*len(agents))))
        market = ConvergentMarket(agents, initial_price=100.0, depth=50.0,
                                  impact=1.0, seed=42)
        prices, sync = market.run_with_sync(1000)

        returns = np.diff(prices) / prices[:-1]
        vol = returns.std()
        running_max = np.maximum.accumulate(prices)
        max_dd = ((prices - running_max) / running_max).min()

        print(f"  {diversity:>10.1f}{n_consensus/len(agents)*100:>11.0f}%"
              f"{vol*100:>10.3f}%{max_dd*100:>8.1f}%"
              f"{sync.mean()*100:>9.0f}%{sync.max()*100:>8.0f}%")

    print("\n  As diversity falls: more agents run the consensus strategy, their")
    print("  noise correlates, action synchronization climbs toward 100%, and the")
    print("  market gets more volatile with deeper drawdowns. The offsetting")
    print("  counterparty disappears — monoculture removes the shock absorber.")
    print("  Layer 3 sweeps this finely and quantifies the fragility tipping point.")
