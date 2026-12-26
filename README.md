# GBP/USD breakout bot

A trading bot for MetaTrader 5, plus an honest test of its rules on four years of prices. By Peter Ngaba.

## Result

**The rules lose money, even with no trading cost.**

| GBP/USD, 15-minute candles, August 2020 to August 2024 | Trades | Winners | Average trade |
|---|---|---|---|
| No trading cost | 29,333 | 32% | -4.3 points |
| With the spread | 29,340 | 30% | -8.1 points |

![Total points gained over time](results/points.png)

(A point is 0.00001. The table trades the same size every time. Risking 1% per trade, a $10,000 account loses 98%.)

The bot buys after a breakout, but over 15 minutes the price tended to fall back instead. The loss shows up in all five calendar years. Doing the opposite does not help much either: the edge is about as small as the spread.

## The rules

- **Buy** when a candle closes above the previous candle's high. **Sell** when it closes below the previous low.
- **Leave** as soon as one candle closes the other way.
- **Risk** 1% of the balance, with a stop 200 points (20 pips) away and a target three times as far.

## What is here

| File | What it does |
|---|---|
| `strategy.py` | The rules. The backtest and the live bot share this code |
| `backtest.py` | Runs the rules on past prices, using the next candle's open and charging the spread |
| `mt5_bot.py` | Runs the rules on a demo account. It prints only, unless told to send orders, and refuses real-money accounts |
| `tests/` | 13 tests, including a check that future prices cannot change past trades |

## Run it

    pip install -r requirements.txt
    pytest
    python backtest.py

This uses made-up random prices. My broker's prices are not included because I do not have the right to share them. To test your own, run `python backtest.py --data yourfile.csv`.

## Limits

- One currency pair and one candle size.
- The spread comes from the broker's file, which shows zero for 39% of candles. Real costs were probably higher.
- The live bot has been tested against a stand-in for MetaTrader, not on a live connection since the rewrite.

I wrote the original bot in a notebook. This version was reorganized, tested and backtested with AI assistance. See the [walkthrough](docs/walkthrough.md). Not investment advice.
