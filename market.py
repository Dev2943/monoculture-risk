"""
Monoculture Risk Project — Layer 1: The Artificial Market.

An agent-based market where the price EMERGES from what traders collectively do.
Agents follow strategies (trend-following or mean-reverting); their net order
flow moves the price via price impact; the new price feeds their next decision.
Crashes and volatility are emergent, not assumed.

Layer 1 builds the mechanism and shows a DIVERSE population produces a stable,
market-like price series — the baseline against which later layers measure the
fragility that emerges as strategy diversity collapses (monoculture).

Complete working implementation — read it, run it, understand it.

Run with: python3 market.py
"""

import numpy as np


# ============================================================
# AGENTS
# ============================================================
class Agent:
    """A trader with a strategy that maps recent price history to an order.

    strategy_type: 'trend' (momentum) or 'mean_revert' (contrarian/value)
    aggressiveness: how large the agent's orders are (position scaling)
    lookback: how many past prices the agent's signal uses
    """
    def __init__(self, strategy_type, aggressiveness, lookback, anchor=None, rng=None):
        self.strategy_type = strategy_type
        self.aggressiveness = aggressiveness
        self.lookback = lookback
        self.anchor = anchor        # for mean-reverters: their 'fair value' estimate
        self.rng = rng or np.random.default_rng()

    def decide(self, prices):
        """Return a signed order: positive = buy, negative = sell.

        Orders are based on the agent's read of recent prices, scaled by
        aggressiveness, plus a little idiosyncratic noise (agents aren't identical).
        """
        if len(prices) <= self.lookback:
            return 0.0

        recent = prices[-self.lookback:]

        if self.strategy_type == "trend":
            # momentum: recent return. Positive return -> buy (chase the trend).
            signal = (recent[-1] - recent[0]) / recent[0]
        else:  # mean_revert
            # value: how far price sits from the agent's anchor. Below anchor -> buy.
            anchor = self.anchor if self.anchor is not None else np.mean(recent)
            signal = (anchor - recent[-1]) / anchor

        noise = self.rng.normal(0, 0.05)     # idiosyncratic component
        return self.aggressiveness * (signal + noise)


# ============================================================
# MARKET
# ============================================================
class Market:
    """A market where net order flow moves the price via price impact."""

    def __init__(self, agents, initial_price=100.0, depth=50.0,
                 impact=1.0, seed=0):
        self.agents = agents
        self.price = initial_price
        self.depth = depth          # market liquidity: higher = smaller moves
        self.impact = impact        # price-impact coefficient
        self.prices = [initial_price]
        self.net_flows = []
        self.rng = np.random.default_rng(seed)

    def step(self):
        """One trading round: agents decide, net flow moves the price."""
        orders = np.array([a.decide(self.prices) for a in self.agents])
        net_demand = orders.sum()
        self.net_flows.append(net_demand)

        # price impact: net demand moves price, scaled by depth (liquidity)
        # a small exogenous noise term represents order flow we don't model
        exo = self.rng.normal(0, 0.001) * self.price
        pct_move = self.impact * net_demand / self.depth / 100.0
        self.price = max(self.price * (1 + pct_move) + exo, 0.01)
        self.prices.append(self.price)
        return self.price

    def run(self, n_steps):
        for _ in range(n_steps):
            self.step()
        return np.array(self.prices)


# ============================================================
# POPULATION BUILDERS
# ============================================================
def build_diverse_population(n_agents=200, seed=1):
    """A healthy market: a mix of trend-followers and mean-reverters with
    varied lookbacks, aggressiveness, and anchors. This is the DIVERSE baseline."""
    rng = np.random.default_rng(seed)
    agents = []
    for i in range(n_agents):
        # roughly half momentum, half value — the stabilizing balance
        stype = "trend" if i % 2 == 0 else "mean_revert"
        aggressiveness = rng.uniform(0.5, 1.5)
        lookback = int(rng.integers(3, 30))       # varied time horizons
        anchor = 100.0 * rng.uniform(0.9, 1.1) if stype == "mean_revert" else None
        agents.append(Agent(stype, aggressiveness, lookback, anchor,
                            rng=np.random.default_rng(seed + i + 1)))
    return agents


# ============================================================
# BASIC BEHAVIOR METRICS
# ============================================================
def summarize(prices, label):
    returns = np.diff(prices) / prices[:-1]
    vol = returns.std()
    # max drawdown
    running_max = np.maximum.accumulate(prices)
    drawdown = (prices - running_max) / running_max
    max_dd = drawdown.min()
    print(f"  {label}")
    print(f"    Steps:              {len(prices)-1}")
    print(f"    Final price:        {prices[-1]:.2f}  (start 100.00)")
    print(f"    Return volatility:  {vol*100:.3f}% per step")
    print(f"    Annualized-ish vol: {vol*np.sqrt(252)*100:.1f}%  (if steps were days)")
    print(f"    Max drawdown:       {max_dd*100:.1f}%")
    print(f"    Largest 1-step move:{np.abs(returns).max()*100:.2f}%")


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    print("=" * 64)
    print("LAYER 1 — ARTIFICIAL MARKET WITH A DIVERSE AGENT POPULATION")
    print("=" * 64)
    print("A healthy market: ~half trend-followers, ~half mean-reverters,")
    print("with varied horizons and anchors. Price emerges from their orders.\n")

    agents = build_diverse_population(n_agents=200)
    n_trend = sum(a.strategy_type == "trend" for a in agents)
    n_mr = sum(a.strategy_type == "mean_revert" for a in agents)
    print(f"  Population: {len(agents)} agents  ({n_trend} trend, {n_mr} mean-revert)\n")

    market = Market(agents, initial_price=100.0, depth=50.0, impact=1.0, seed=42)
    prices = market.run(n_steps=1000)

    summarize(prices, "Diverse-population market (the stable baseline):")

    print("\n  This is the baseline. The price fluctuates like a real market but")
    print("  the mean-reverters absorb what the trend-followers push — so moves")
    print("  stay bounded. Layer 2 introduces the DIVERSITY KNOB; Layer 3 will")
    print("  show fragility rising as we turn the population toward monoculture.")
