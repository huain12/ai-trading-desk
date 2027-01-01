# Paper Research Brief - 2027-01-01

Paper trading only. No real orders, no keys, no profit promise.
Bot LOCKED: STOP.flag present (empty, intact). Normal scanner exits locked;
only the read-only `python engines/scanner.py --dry-run` was run.

## Calendar (data/calendar.csv) - confirmed events only
- 6x OKX funding settlements BTC/ETH: 2027-01-01 16:00, 2027-01-02 00:00 and
  08:00 UTC (default 8h cycle). Source: https://www.okx.com/help/perps-funding-fee-mechanism
- 2027-01-13 13:30 UTC: US CPI (Dec 2026), 08:30 ET.
  Source: https://www.bls.gov/schedule/news_release/cpi.htm
- 2027-01-27 19:00 UTC: FOMC decision (meeting Jan 26-27, tentative schedule),
  14:00 ET. Source: https://www.federalreserve.gov/newsevents/pressreleases/monetary20261112a.htm
- Token unlocks: none added - no date+amount verified from a credible source,
  so nothing was guessed.

## Scanner dry-run (2027-01-01 ~10:38 UTC, OKX public)
- BTC 49473.1 funding 0.0007% | ETH 1613.81 -0.0008% | SOL 60.67 0.0053% |
  XRP 0.7483 -0.0050% | DOGE 0.04653 0.0054%. All fresh (<10 min), 0 stale skips.
- Calendar events next 24h: 6. Would-be cards: 6 detected, 2 after
  graveyard/batch dedupe + 4/day cap (BTC + ETH funding_reset observe cards).
  NOT written to inbox (dry-run, locked).
- Workflow market_scanner.yml verified: git add only ideas/ reports/.

## Napkin / backtest check
- ideas/inbox.md real cards: 0 (template only). ideas/survivors.md: 0.
  reports/winners.csv rows: 0.
- Napkin: no scored ideas to test.
- Backtest re-check (BTC 3000x1h, evaluate only, nothing recorded):
  funding_extreme_fade FAIL 0 trades; round_number_fade FAIL 1235 trades
  PF_r 0.399 PF_h 0.547; weekend_momentum FAIL 49 trades PF_r 0.407 PF_h 0.703;
  liquidation_proxy_rebound FAIL 21 trades PF_r 0.0 PF_h 0.525.
  All 4 remain buried in ideas/graveyard.md. No winner, paper engine takes no trades.

## Safety
- STOP.flag intact empty. git ls-files: no .env, no secrets tracked.
- Risk wall untouched (deterministic plain Python).

## Decision needing you (max 3)
1. Bot stays LOCKED until you manually remove STOP.flag for paper scanning.
2. No strategy has passed the gates; keep research running, do not lower gates.

## Update 2027-01-01 (locked cycle)
- STOP.flag still present/intact: scanning LOCKED. The 2 BTC/ETH
  funding_reset observe cards were NOT written to ideas/inbox.md.
- Napkin: 0 eligible inbox cards, logged honestly in reports/napkin.md
  and reports/trials.csv (skipped, no invented result).
- Counts: inbox 0, survivors 0, winners 0. Gates unchanged, not lowered.
- risk/risk_wall.py untouched; no .env/secrets tracked.

## 3 NEW gap-based ideas - FOR HUMAN APPROVAL ONLY
Not in inbox, not backtested. Approve by number before any card is written.

### Idea A: funding_reset_drift (observe)
- Behavior: In the hour before an 8h funding settlement, price drifts
  against the crowded side as leveraged traders close/reduce to avoid
  paying funding, then partially snaps back after settlement.
- Why it repeats: Funding is a scheduled cash payment every 8h
  (00/08/16 UTC); paying it is optional if you close first, so closing
  flow clusters before the timestamp, every single day.
- Trigger: Funding rate sign known 1h before settlement; observe
  BTC/ETH move from T-60m to T, and T to T+60m.
- Direction: Against funding-paying side before T, reversal after T.
- Disproof: Median pre-settlement move after fees <= 0 or no better
  than ordinary non-settlement hours (controls) in napkin test.
- Gap filled: funding_extreme_fade died with 0 trades (extreme never
  happened). This tests NORMAL funding levels with exact known timing,
  a different trigger - not a renamed extreme fade.

### Idea B: macro_release_continuation
- Behavior: After CPI/FOMC releases (calendar.csv, confirmed UTC
  times), the first 15-minute impulse direction continues over the
  next 2 hours as slower money reprices.
- Why it repeats: Scheduled releases force simultaneous repricing;
  fast traders move first, funds/allocators adjust after, same
  sequence at every release.
- Trigger: Confirmed release time; direction = sign of first 15m
  BTC move; paper entry only after that window closes.
- Direction: With the first-15m impulse, 2h hold, hard stop.
- Disproof: <12/20 past releases continue, or median net after fees
  <= 0 vs ordinary same-time controls.
- Gap filled: No scheduled-event idea has been tested yet; all 4 dead
  ideas were price-pattern based. Uses the confirmed calendar.

### Idea C: session_open_range_break
- Behavior: London (08:00 UTC) and New York (13:30 UTC) session
  opens bring scheduled liquidity; a break of the first 30-minute
  range continues in that direction during the session.
- Why it repeats: Desks/staff start at fixed local times daily;
  overnight positions get adjusted at the open, creating directional
  flow that repeats on weekdays.
- Trigger: Weekday session open, first 30m high/low set, break with
  volume above recent median.
- Direction: With the range break, timed exit before session close.
- Disproof: Breaks fail (return inside range) as often as ordinary
  30m ranges at random times, or median net after fees <= 0.
- Gap filled: Time-of-day structure untested. Different from
  weekend_momentum (day-of-week) and round_number_fade (price level,
  against the move) - this is session timing, with the move.
