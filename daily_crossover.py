"""The classic 50/200-day "golden cross", tested on daily prices.

Usage: python daily_crossover.py --data yourdaily.csv
Buy when the 50-day average is above the 200-day average, sell when it is below, and hold until they cross again.
No stop or target. The file needs the columns time, open and close.
"""
import argparse

import numpy as np
import pandas as pd

from strategy import POINT


def run(prices, fast=50, slow=200, spread_points=20):
    """Daily returns after costs, and the side held each day (1 or -1)."""
    p = prices.set_index("time")
    averages = p["close"].rolling(fast).mean() - p["close"].rolling(slow).mean()
    side = np.sign(averages).shift(1)                       # decide on yesterday's close, trade at today's open
    held = side * (p["open"].shift(-1) / p["open"] - 1)     # from this open to the next
    trades = side.diff().abs().fillna(side.abs())           # 2 when it flips from a buy to a sell
    returns = held - trades / 2 * spread_points * POINT / p["open"]
    keep = held.notna()
    return returns[keep], side[keep]


def summarize(returns, side):
    growth = (1 + returns).cumprod()
    years = (returns.index[-1] - returns.index[0]).days / 365.25
    return {"crossovers": int((side.diff().abs() > 0).sum()), "years": round(years, 1),
            "return_per_year_%": round(100 * (growth.iloc[-1] ** (1 / years) - 1), 2),
            "sharpe": round(float(np.sqrt(252) * returns.mean() / returns.std()), 2),
            "worst_drop_%": round(100 * (growth / growth.cummax().clip(lower=1) - 1).min(), 1)}


def sharpe_range(returns, draws=3000, block=20, seed=0):
    """95% range for the Sharpe ratio, from resampling the days in blocks."""
    rng, v = np.random.default_rng(seed), returns.to_numpy()
    out = []
    for _ in range(draws):
        starts = rng.integers(0, len(v) - block, len(v) // block)
        sample = np.concatenate([v[s:s + block] for s in starts])
        out.append(np.sqrt(252) * sample.mean() / sample.std())
    return tuple(np.percentile(out, [2.5, 97.5]).round(2))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", required=True)
    prices = pd.read_csv(p.parse_args().data, parse_dates=["time"])
    returns, side = run(prices)
    print(summarize(returns, side), "95% range for Sharpe:", sharpe_range(returns))


if __name__ == "__main__":
    main()
