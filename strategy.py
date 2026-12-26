"""The trading rules, kept apart from the broker and the backtest so both use the same code.

All distances are in points. For GBP/USD one point is 0.00001, so 200 points is 20 pips.
One standard lot (100,000 pounds) gains or loses $1 per point.
"""
import math

POINT = 0.00001
DOLLARS_PER_POINT_PER_LOT = 1.0


def signal(last, previous):
    """Compare the two most recent finished candles. Returns 1 (buy), -1 (sell) or 0."""
    if last["close"] > previous["high"]:
        return 1
    if last["close"] < previous["low"]:
        return -1
    return 0


def averages(closes, fast=20, slow=50):
    """Fast and slow exponential moving averages. Each value uses that candle and earlier ones only."""
    return closes.ewm(span=fast, adjust=False).mean(), closes.ewm(span=slow, adjust=False).mean()


def trend(fast, slow):
    """1 if the fast average is above the slow one (rising), -1 if below, 0 if equal."""
    return int(fast > slow) - int(fast < slow)


def should_exit(position, last, previous):
    """Leave a trade as soon as one candle closes against it."""
    return (position == 1 and last["close"] < previous["close"]) or (
        position == -1 and last["close"] > previous["close"])


def lot_size(balance, risk_percent, stop_points):
    """Lots that lose about `risk_percent` of the balance if the stop is hit, rounded down to 0.01."""
    if balance <= 0 or stop_points <= 0:
        return 0.0
    lots = balance * risk_percent / 100 / (stop_points * DOLLARS_PER_POINT_PER_LOT)
    return math.floor(lots * 100 + 1e-9) / 100


def stop_and_target(position, entry, stop_points, reward_ratio):
    """Stop loss and take profit prices for a buy (1) or a sell (-1)."""
    stop = entry - position * stop_points * POINT
    target = entry + position * stop_points * reward_ratio * POINT
    return round(stop, 5), round(target, 5)
