"""Run the rules on a MetaTrader 5 demo account (Windows only).

Set MT5_LOGIN, MT5_PASSWORD and MT5_SERVER as environment variables, then:
    python mt5_bot.py                 prints what it would do and sends nothing
    python mt5_bot.py --send-orders   sends orders, and refuses any account that is not a demo
"""
import argparse
import os
import time

from strategy import lot_size, should_exit, signal, stop_and_target

SYMBOL = "GBPUSD"
RISK_PERCENT, STOP_POINTS, REWARD_RATIO = 1.0, 200, 3.0
MAGIC = 499          # marks this bot's own trades, so it never touches others
CANDLE_SECONDS = 15 * 60


def connect(mt5):
    ok = mt5.initialize(login=int(os.environ["MT5_LOGIN"]), password=os.environ["MT5_PASSWORD"],
                        server=os.environ["MT5_SERVER"])
    if not ok:
        raise RuntimeError(f"Could not connect: {mt5.last_error()}")


def require_demo(mt5):
    if mt5.account_info().trade_mode != mt5.ACCOUNT_TRADE_MODE_DEMO:
        raise RuntimeError("This is not a demo account. No orders sent.")


def my_position(mt5):
    mine = [p for p in (mt5.positions_get(symbol=SYMBOL) or []) if p.magic == MAGIC]
    return mine[0] if mine else None


def plan(mt5):
    """Look at the last two finished candles and return the orders to send, if any."""
    previous, last = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_M15, 1, 2)
    tick = mt5.symbol_info_tick(SYMBOL)
    open_trade = my_position(mt5)
    side = 0 if open_trade is None else (1 if open_trade.type == mt5.POSITION_TYPE_BUY else -1)
    want = signal(last, previous)
    base = {"action": mt5.TRADE_ACTION_DEAL, "symbol": SYMBOL, "magic": MAGIC,
            "type_time": mt5.ORDER_TIME_GTC, "type_filling": mt5.ORDER_FILLING_IOC}
    orders = []
    if side and (want == -side or should_exit(side, last, previous)):
        orders.append({**base, "position": open_trade.ticket, "volume": open_trade.volume,
                       "type": mt5.ORDER_TYPE_SELL if side == 1 else mt5.ORDER_TYPE_BUY,
                       "price": tick.bid if side == 1 else tick.ask, "comment": "close"})
        side = 0
    if not side and want:
        price = tick.ask if want == 1 else tick.bid
        stop, target = stop_and_target(want, price, STOP_POINTS, REWARD_RATIO)
        lots = lot_size(mt5.account_info().balance, RISK_PERCENT, STOP_POINTS)
        if lots > 0:
            orders.append({**base, "volume": lots, "price": price, "sl": stop, "tp": target, "comment": "open",
                           "type": mt5.ORDER_TYPE_BUY if want == 1 else mt5.ORDER_TYPE_SELL})
    return orders


def step(mt5, send):
    """Send the planned orders in turn. Stop if one fails, so a failed close is never followed by an open."""
    for order in plan(mt5):
        print(order["comment"], order["volume"], "lots at", order["price"])
        if send:
            require_demo(mt5)
            result = mt5.order_send(order)
            if result is None or result.retcode != mt5.TRADE_RETCODE_DONE:
                print("Order failed:", mt5.last_error() if result is None else result.retcode)
                return False
    return True


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--send-orders", action="store_true")
    send = p.parse_args().send_orders
    import MetaTrader5 as mt5
    connect(mt5)
    try:
        if send:
            require_demo(mt5)
        while True:
            time.sleep(CANDLE_SECONDS - time.time() % CANDLE_SECONDS + 1)   # just after each candle closes
            step(mt5, send)
    finally:
        mt5.shutdown()


if __name__ == "__main__":
    main()
