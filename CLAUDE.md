# AI Trading Desk - Rules (read before touching anything)

Strictly PAPER TRADING ONLY. Never add real order execution, exchange API
keys, or private keys. Never read, edit, or commit `.env` files.
`STOP.flag` in the root means the bot is locked; no code may delete it -
only the human removes it manually after review. The AI/LLM layer must
NEVER override or modify `risk/risk_wall.py`; all risk checks are 100%
deterministic plain Python.

## The 8 stages

1. **Architecture** - Start with a habit the market repeats. Every idea is
   a prediction written before any test. If it fails, the reason goes to
   the graveyard and the whole bot checks that file before accepting
   anything new.
2. **Lead Agent scoring** - Score Cause / Timing / History / Room for fees,
   0-3 each (max 12). Below 9/12 dies. Survivors get a 10-minute napkin
   test: 20 recent matching events vs 20 ordinary control periods on the
   first 75% of history. Pass = at least 12/20 move as predicted and the
   median net move after fees is positive and beats controls.
3. **Market Scanner** - Every 2 hours: next 24h of scheduled events
   (token unlocks, funding resets, index rebalances) from
   `data/calendar.csv` plus last 2h of price/volume/funding behavior.
   Public data only. Skip symbols with data older than 10 minutes; missing
   data is marked missing, never guessed. Max 4 new ideas/day, one pending
   per behavior, deduped against the graveyard.
4. **Strategy Lab** - A surviving idea becomes a locked rule strategy
   (max 3 tunable parameters, rules fixed before testing) plus two
   fake-event twins shifted +/-24h and a BTC-only control. If a fake event
   trades as well as the real one, the explanation is probably wrong:
   bury the idea, do not rename and retry.
5. **Backtest Gates** - First 75% of history = research (3 consecutive
   periods), final 25% = hidden holdout, tested ONCE. Next-candle entry,
   fees + funding + 3-5x slippage. Pass needs ALL of: profit factor >= 1.2
   on research AND hidden, max drawdown <= 8%, >= 120 trades (>= 30 in
   hidden), still positive with 1 extra candle delay and with the top 5
   best trades removed, beats twins and BTC control.
6. **Deterministic Risk Wall** - Plain Python, no AI. 0.5% risk per trade,
   0.75% per behavior family, 1.5% total open risk, max 4 open trades,
   daily loss lock at -1%, weekly at -2%, 5% drawdown creates STOP.flag,
   spread above 3x its 7-day median skips the entry. Every decision is
   logged to `reports/risk.log`. Same behavior = same limit, however many
   strategies bet on it.
7. **24/7 Paper Execution Loop** - Only strategies in
   `reports/winners.csv` run. Before every entry: STOP.flag check, price
   no older than 60 seconds, signal inside its time window, risk wall
   approval. Taken and skipped signals are both recorded; skipped signals
   are imaginary trades in `reports/skipped.csv` and never touch the
   paper balance. Unique `order_id`s prevent double fills after restarts.
   A strategy auto-pauses after 20 closed trades if win rate < 50% and
   net average after costs is negative.
8. **Night Shift** - Nightly summary of paper trades, skipped signals and
   the graveyard into `reports/brief.md`, with at most 3 decisions for the
   human. It never modifies strategies by itself. Sunday: exactly 3 new
   ideas proposed from gaps in the logs, each scored and napkin-tested.

## Strict rules

- Every idea needs a plain-English reason why the market repeats the
  behavior: who is forced to trade, and why will they do it again?
  No reason it repeats, no test.
- Every failed idea goes to `ideas/graveyard.md` with its cause of death
  and the failed stage. Reject renamed duplicates of buried ideas.
- Write the prediction before the event. Never rewrite it after seeing
  the result. The hidden 25% of data gets one look, at the final gate.
- Paper money only, always. A strategy passing every gate earns a human
  decision, not real orders. Profit is never promised; most ideas dying
  in testing is the system working correctly.
