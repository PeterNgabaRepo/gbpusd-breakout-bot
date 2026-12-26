"""Test the rules on past 15-minute prices.

Usage: python backtest.py --data data/sample.csv
The file needs the columns time, open, high, low, close and spread (in points).

How a trade is filled:
- A signal uses finished candles only, and the order fills at the next candle's open.
- Prices are bids. Buys pay the spread going in and sells pay it coming out.
- If one candle touches both the stop and the target, the stop is assumed to come first.
"""
import argparse
from dataclasses import dataclass

import numpy as np
import pandas as pd

from strategy import DOLLARS_PER_POINT_PER_LOT, POINT, averages, lot_size, should_exit, signal, stop_and_target, trend


@dataclass
class Settings:
    balance: float = 10_000.0
    risk_percent: float = 1.0
    fixed_lots: float = 0.0        # above 0: trade this size every time instead of a share of the balance
    stop_points: int = 200
    reward_ratio: float = 3.0
    min_spread: float = 0.0        # use at least this many points, whatever the file says
    charge_spread: bool = True
    rules: str = "breakout"        # "breakout", "breakout + trend" or "crossover"


def load(path):
    prices = pd.read_csv(path, parse_dates=["time"])
    return prices[["time", "open", "high", "low", "close", "spread"]].sort_values("time").reset_index(drop=True)


def run(prices, settings=None):
    """Return (trades, balance after each candle)."""
    s = settings or Settings()
    rows = prices.to_dict("records")
    direction = [trend(f, w) for f, w in zip(*averages(prices["close"]))]
    balance, position = s.balance, 0
    entry = stop = target = lots = 0.0
    entry_time = None
    trades, curve = [], []

    def close(price, time, reason):
        nonlocal balance, position
        points = position * (price - entry) / POINT
        profit = points * lots * DOLLARS_PER_POINT_PER_LOT
        balance += profit
        trades.append({"entry_time": entry_time, "exit_time": time, "side": "buy" if position == 1 else "sell",
                       "lots": lots, "points": round(points, 1), "profit": round(profit, 2), "exit": reason})
        position = 0

    for i in range(2, len(rows)):
        now, last, previous = rows[i], rows[i - 1], rows[i - 2]
        spread = max(now["spread"], s.min_spread) * POINT if s.charge_spread else 0.0
        if s.rules == "crossover":              # always on the side of the trend, once 50 candles have passed
            want = direction[i - 1] if i > 50 else 0
            leave = False
        else:
            want = signal(last, previous)
            leave = position and (want == -position or should_exit(position, last, previous))
            if s.rules == "breakout + trend" and want != direction[i - 1]:
                want = 0                        # skip breakouts that go against the trend

        # 1. At the open, act on the candle that just finished.
        if position and (leave or want == -position):
            close(now["open"] + (spread if position == -1 else 0), now["time"], "rule")
        if not position and want:
            lots = s.fixed_lots or lot_size(balance, s.risk_percent, s.stop_points)
            if lots > 0:
                position = want
                entry = now["open"] + (spread if want == 1 else 0)
                stop, target = stop_and_target(want, entry, s.stop_points, s.reward_ratio)
                entry_time = now["time"]

        # 2. During the candle, check the stop first, then the target.
        if position == 1:
            if now["low"] <= stop:
                close(min(stop, now["open"]), now["time"], "stop")
            elif now["high"] >= target:
                close(target, now["time"], "target")
        elif position == -1:
            if now["high"] + spread >= stop:
                close(max(stop, now["open"] + spread), now["time"], "stop")
            elif now["low"] + spread <= target:
                close(target, now["time"], "target")
        curve.append((now["time"], balance))

    if position:
        close(rows[-1]["close"] + (spread if position == -1 else 0), rows[-1]["time"], "end")
        curve[-1] = (rows[-1]["time"], balance)
    return pd.DataFrame(trades), pd.Series(dict(curve), dtype=float)


def summarize(trades, curve, start_balance):
    daily = curve.resample("1D").last().ffill()
    daily = daily[daily.index.dayofweek < 5].pct_change().dropna()
    sharpe = float(np.sqrt(252) * daily.mean() / daily.std()) if len(daily) > 1 and daily.std() > 0 else float("nan")
    n = len(trades)
    return {
        "trades": n,
        "win_rate_%": round(100 * (trades["profit"] > 0).mean(), 1) if n else float("nan"),
        "avg_points": round(trades["points"].mean(), 2) if n else float("nan"),
        "return_%": round(100 * (curve.iloc[-1] / start_balance - 1), 1),
        "worst_drop_%": round(100 * (curve / curve.cummax().clip(lower=start_balance) - 1).min(), 1),
        "sharpe": round(sharpe, 2),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", default="data/sample.csv")
    p.add_argument("--min-spread", type=float, default=0.0)
    a = p.parse_args()
    prices = load(a.data)
    results = {}
    for rules in ("breakout", "breakout + trend", "crossover"):
        for cost, charge in (("no cost", False), ("with spread", True)):
            s = Settings(balance=1_000_000, fixed_lots=0.1, charge_spread=charge, min_spread=a.min_spread, rules=rules)
            trades, curve = run(prices, s)
            row = summarize(trades, curve, s.balance)
            results[f"{rules}, {cost}"] = {k: row[k] for k in ("trades", "win_rate_%", "avg_points")}
    print(f"{prices.time.iloc[0]} to {prices.time.iloc[-1]}, {len(prices):,} candles")
    print(pd.DataFrame(results).T.to_string())


if __name__ == "__main__":
    main()
