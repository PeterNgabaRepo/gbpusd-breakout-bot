# GBP/USD breakout bot

A trading bot for MetaTrader 5, plus an honest test of its rules on four years of prices. By Peter Ngaba.

## Result

**All three versions lose money, even with no trading cost.**

GBP/USD, 15-minute candles, August 2020 to August 2024:

| Rules | Trades | Winners | Average trade, no cost | Average trade, with the spread |
|---|---|---|---|---|
| Breakout (the live bot) | 29,333 | 32% | -4.3 points | -8.1 points |
| Breakout, only with the trend | 15,158 | 32% | -4.3 points | -8.0 points |
| Moving average crossover | 5,206 | 28% | -5.4 points | -8.6 points |

![Total points gained by the breakout rules over time](results/points.png)

(A point is 0.00001. Trades and winners are for the no-cost run. Every trade is the same size. Risking 1% per trade on the breakout rules, a $10,000 account loses 98%.)

The bot buys after a breakout, but over 15 minutes the price tended to fall back instead. The loss shows up in all five calendar years. Following the trend cut the number of trades in half and left the average loss the same. The crossover result without costs is small enough to be chance. Doing the opposite does not help much either: the edge is about as small as the spread.

## The rules

- **Buy** when a candle closes above the previous candle's high. **Sell** when it closes below the previous low.
- **Leave** as soon as one candle closes the other way.
- **Risk** 1% of the balance, with a stop 200 points (20 pips) away and a target three times as far.

The two moving average versions, tested only in the backtest:

- **Trend:** the average of recent prices over 20 candles compared with 50 candles. If the fast one is higher, the trend is up. The filter skips breakouts against it.
- **Crossover:** buy when the fast average moves above the slow one, sell when it moves below. Same stop and target. If a stop is hit, it re-enters while the trend still holds.

The 20 and 50 come from my original notebook. A 50 and 200 pair was also tested and lost slightly more: -4.6 points for the trend filter and -8.2 for the crossover, before costs.

## The 50/200-day golden cross

The best known moving average rule, tested the usual way: daily candles, no stop, always on the side of the trend.

| GBP/USD, daily, 1994 to 2024 | |
|---|---|
| Crossovers | 47 |
| Return per year | -0.5% |
| Sharpe ratio | -0.01 (95% range: -0.34 to 0.34) |
| Worst drop | -39% |

It roughly broke even, and nothing here says it has an edge. This assumes a 20-point cost per trade and leaves out overnight interest.

## Where this came from

The bot began as my independent study at UMBC (MATH 499, 2022), written in MQL5 from a book template. That first version traded when the price crossed a 50-period moving average, with a stop loss but no way to take a profit. In its test on hourly GBP/USD, all 84 trades lost, and $10,000 became $559. The lesson was that a stop loss limits the damage but does not create an edge. The later Python version, tested here, added a profit target and an exit rule.

## Why GBP/USD

- **It fits the trading hours I planned for.** My study focused on 8 to 11 AM New York time, when the London and New York markets are both open and trading is heaviest. GBP/USD is one of the main pairs in that window. (The tests here cover all hours.)
- **Cheap to trade.** It is one of the most traded currency pairs, so the spread is small: about 4 points on average in this file, against about 76 points of movement in a typical 15-minute candle.
- **It moves enough.** A typical day covers about 930 points, so a stop of 200 and a target of 600 can both be reached.
- **Simple sizing.** It is priced in dollars, so one lot is worth $1 per point in a dollar account. No extra conversion can hide a mistake.

The downside is that one pair says nothing about the others.

## What is here

| File | What it does |
|---|---|
| `strategy.py` | The rules. The backtest and the live bot share this code |
| `backtest.py` | Runs the rules on past prices, using the next candle's open and charging the spread |
| `daily_crossover.py` | Tests the 50/200-day golden cross on daily prices |
| `mt5_bot.py` | Runs the rules on a demo account. It prints only, unless told to send orders, and refuses real-money accounts |
| `tests/` | 18 tests, including a check that future prices cannot change past trades |

## Run it

    pip install -r requirements.txt
    pytest
    python backtest.py

This uses made-up random prices. My broker's prices are not included because I do not have the right to share them. To test your own, run `python backtest.py --data yourfile.csv`.

## Limits

- One currency pair. The bot itself was tested on one candle size.
- The spread comes from the broker's file, which shows zero for 39% of candles. Real costs were probably higher.
- The live bot has been tested against a stand-in for MetaTrader, not on a live connection since the rewrite.

I wrote the original bot. This version was reorganized, tested and backtested with AI assistance. See the [walkthrough](docs/walkthrough.md). Not investment advice.
