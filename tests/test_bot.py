import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import daily_crossover
import mt5_bot
from backtest import Settings, run
from make_sample_data import build
from strategy import averages, lot_size, should_exit, signal, stop_and_target, trend


def bar(o, h, l, c):
    return {"open": o, "high": h, "low": l, "close": c}


FLAT, UP, DOWN = bar(1.30, 1.301, 1.299, 1.30), bar(1.30, 1.303, 1.30, 1.302), bar(1.30, 1.30, 1.297, 1.298)


def test_signal_and_exit():
    assert (signal(UP, FLAT), signal(DOWN, FLAT), signal(FLAT, FLAT)) == (1, -1, 0)
    assert should_exit(1, DOWN, FLAT) and not should_exit(1, UP, FLAT)
    assert should_exit(-1, UP, FLAT) and not should_exit(-1, DOWN, FLAT)


def test_position_size_risks_one_percent():
    assert lot_size(10_000, 1, 200) == 0.5            # 0.5 lots x 200 points x $1 = $100
    assert lot_size(10_150, 1, 200) == 0.5            # always rounds down
    assert lot_size(100, 1, 200) == 0 and lot_size(-5, 1, 200) == 0


def test_stop_and_target_are_on_the_right_sides():
    assert stop_and_target(1, 1.30, 200, 3) == (1.298, 1.306)
    assert stop_and_target(-1, 1.30, 200, 3) == (1.302, 1.294)


def prices(bars, spread=0):
    t = pd.date_range("2026-01-05", periods=len(bars), freq="15min")
    return pd.DataFrame([{"time": a, **b, "spread": spread} for a, b in zip(t, bars)])


def test_stop_loses_one_percent_and_comes_before_target():
    both = bar(1.302, 1.310, 1.299, 1.302)            # touches the stop (1.300) and the target (1.308)
    trades, curve = run(prices([FLAT, UP, both]))
    assert list(trades["exit"]) == ["stop"] and trades.profit[0] == -100
    assert curve.iloc[-1] == pytest.approx(9900)


def test_target_makes_three_times_the_risk():
    trades, _ = run(prices([FLAT, UP, bar(1.302, 1.309, 1.302, 1.309)]))
    assert list(trades["exit"]) == ["target"] and trades.profit[0] == 300


def test_buys_and_sells_each_pay_the_spread_once():
    for move, end in ((UP, 1.302), (DOWN, 1.298)):
        trades, _ = run(prices([FLAT, move, bar(end, end, end, end)], spread=10))
        assert trades.points[0] == -10


@pytest.mark.parametrize("rules", ["breakout", "breakout + trend", "crossover"])
def test_the_future_does_not_change_past_trades(rules):
    p = build(1500)
    changed = p.copy()
    changed.loc[1000:, ["open", "high", "low", "close"]] += 0.05
    a, b = run(p, Settings(rules=rules))[0], run(changed, Settings(rules=rules))[0]
    cut = p.time[999]
    pd.testing.assert_frame_equal(a[a.exit_time < cut], b[b.exit_time < cut])


def test_trend_filter_only_trades_with_the_trend():
    p = build(3000)
    trades, _ = run(p, Settings(rules="breakout + trend"))
    fast, slow = averages(p["close"])
    known = {t: trend(f, s) for t, f, s in zip(p.time.shift(-1), fast, slow)}   # known when the next candle opens
    assert len(trades) > 50
    assert all(known[t] == (1 if side == "buy" else -1) for t, side in zip(trades.entry_time, trades.side))


def test_profits_add_up_to_the_balance():
    p = build(2000)
    trades, curve = run(p, Settings(balance=50_000))
    assert 50_000 + trades.profit.sum() == pytest.approx(curve.iloc[-1], abs=0.01 * len(trades))


class FakeMT5:
    """Stands in for MetaTrader, so the live code can be tested anywhere."""
    ACCOUNT_TRADE_MODE_DEMO, POSITION_TYPE_BUY, ORDER_TYPE_BUY, ORDER_TYPE_SELL = 0, 0, 0, 1
    TRADE_ACTION_DEAL = ORDER_TIME_GTC = ORDER_FILLING_IOC = TIMEFRAME_M15 = 1
    TRADE_RETCODE_DONE = 10009

    def __init__(self, bars, positions=(), mode=0, retcode=10009):
        self.bars, self.positions, self.mode, self.retcode, self.sent = bars, list(positions), mode, retcode, []

    def copy_rates_from_pos(self, *_): return self.bars
    def symbol_info_tick(self, _): return NS(bid=1.302, ask=1.3021)
    def account_info(self): return NS(balance=10_000, trade_mode=self.mode)
    def positions_get(self, symbol): return self.positions
    def last_error(self): return "error"

    def order_send(self, order):
        self.sent.append(order)
        return NS(retcode=self.retcode)


def test_dry_run_sends_nothing():
    m = FakeMT5([FLAT, UP])
    assert mt5_bot.step(m, send=False) and m.sent == []


def test_opens_a_buy_with_stop_and_target():
    m = FakeMT5([FLAT, UP])
    mt5_bot.step(m, send=True)
    (o,) = m.sent
    assert (o["volume"], o["price"], o["sl"], o["tp"]) == (0.5, 1.3021, 1.3001, 1.3081)


def test_real_money_account_is_refused():
    m = FakeMT5([FLAT, UP], mode=2)
    with pytest.raises(RuntimeError):
        mt5_bot.step(m, send=True)
    assert m.sent == []


def test_failed_close_is_not_followed_by_a_new_trade():
    mine = NS(magic=mt5_bot.MAGIC, type=0, ticket=7, volume=0.5)
    m = FakeMT5([FLAT, DOWN], [mine], retcode=1)
    assert not mt5_bot.step(m, send=True)
    assert [o["comment"] for o in m.sent] == ["close"]


def test_other_trades_are_left_alone():
    m = FakeMT5([FLAT, bar(1.30, 1.3005, 1.2995, 1.2999)], [NS(magic=0, type=0, ticket=1, volume=1.0)])
    mt5_bot.step(m, send=True)
    assert m.sent == []


def test_daily_crossover_buys_rising_prices_and_sells_falling_ones():
    days = pd.date_range("2020-01-01", periods=600, freq="D")
    up = pd.Series(range(600)) * 0.001 + 1.0
    for close, side in ((up, 1), (up[::-1].reset_index(drop=True), -1)):
        returns, held = daily_crossover.run(pd.DataFrame({"time": days, "open": close, "close": close}))
        assert (held == side).all() and returns.iloc[1:].gt(0).all()


def test_daily_crossover_uses_no_future_prices():
    p = build(1200)[["open", "close"]].assign(time=pd.date_range("2020-01-01", periods=1200, freq="D"))
    changed = p.copy()
    changed.loc[900:, ["open", "close"]] *= 1.2
    a, b = daily_crossover.run(p)[0], daily_crossover.run(changed)[0]
    pd.testing.assert_series_equal(a[a.index < p.time[899]], b[b.index < p.time[899]])
