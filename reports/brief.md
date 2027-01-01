# Night Shift Brief - 2027-01-01

Paper trading only. No real orders, no keys, no profit promise.

## What happened
- Bot locked (STOP.flag): YES
- Approved strategies (winners.csv): 0
- Paper trades: 0 open, 0 closed, net closed PnL 0.00%
- Skipped/imaginary signals logged: 0
- Ideas buried in graveyard: 4

## Decisions needing you (max 3)
1. Bot is LOCKED by STOP.flag. Remove it manually only when you want paper scanning/trading to run.
2. No strategy has passed every gate yet, so the paper engine correctly takes no trades. Keep research running; do not lower the gates.

## Rules reminder
- Every failed idea stays in ideas/graveyard.md with its cause of death; renamed duplicates are rejected.
- Risk wall is deterministic plain Python; AI never edits it.
- Real-money trading is never done by this repo.
