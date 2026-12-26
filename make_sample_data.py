"""Write made-up 15-minute prices, so the backtest runs without a broker. They are random and have no pattern."""
import numpy as np
import pandas as pd


def build(candles=5000, seed=3):
    rng = np.random.default_rng(seed)
    steps = rng.normal(0, 0.0002, (candles, 8))
    path = 1.30 + steps.cumsum().reshape(candles, 8)
    first = np.r_[1.30, path[:-1, -1]]
    inside = np.column_stack([first, path])
    times = pd.date_range("2026-01-05", periods=candles * 2, freq="15min")
    times = times[times.dayofweek < 5][:candles]
    prices = pd.DataFrame({"open": first, "high": inside.max(1), "low": inside.min(1), "close": path[:, -1]}).round(5)
    return prices.assign(time=times, spread=rng.integers(0, 8, candles))


if __name__ == "__main__":
    build().to_csv("data/sample.csv", index=False)
    print("Wrote data/sample.csv")
