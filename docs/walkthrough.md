# Walkthrough

**The idea.** If a candle closes above the last high, buyers may be in control, so buy. The test asks whether that is true often enough to pay for the trades.

**Position size.** Risk 1% of $10,000, which is $100. The stop is 200 points away, and one lot moves $1 per point, so 100 / 200 = 0.5 lots.

**Why it needs few winners, and still loses.** The target is three times the stop, so with only those two exits it would need to win 1 time in 4. But 97% of trades leave through the "one candle against me" rule, long before the target. Those trades lose 2.6 points on average before costs.

**What the rewrite fixed**

- The old bot read `positions_get()[0]`, the first open trade of any kind. It could have closed a trade that was not its own. Trades now carry a tag.
- It slept 15 minutes between checks, so it drifted away from the candle close. It now waits for the next candle.
- It opened a new trade even if closing the old one failed. It now stops.
- It printed the settings file, password included. Logins now come from environment variables.

**How I know the backtest is right.** Two separate calculations agree with it: holding for one candle after each signal loses 2.5 points, and using only the rule exits loses 4.2. A test changes the later prices and checks that earlier trades stay the same.

**The moving averages.** They are exponential, so recent candles count more. Each value uses only that candle and earlier ones. The crossover is also called a golden cross (up) or death cross (down).

**Questions to expect**

- *Why GBP/USD?* My plan was to trade the hours when London and New York are both open, and it is one of the main pairs then. It is also busy and cheap to trade, moves enough each day to reach the stop or the target, and is priced in dollars, which keeps position sizing simple.
- *What about the golden cross?* On 31 years of daily prices the 50/200-day rule crossed only 47 times and roughly broke even. With so few trades, no one could prove it works or fails from this pair alone.
- *What went wrong in the first version?* It had a stop loss but no profit target, so every trade that closed was a loss. 84 out of 84.
- *Why publish a losing strategy?* The test did its job. Finding this out on old prices is free.
- *What would you try next?* The obvious fix, a moving average trend filter, is already tested and did not help. Next would be a rule for falling back after a breakout, picked on the early years and checked once on the later ones.
- *Why not just reverse it?* Before costs that gains about 4 points a trade. The average spread in the file is also about 4 points.
