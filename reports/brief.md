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
