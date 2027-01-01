# AI Trading Desk (Paper Trading Only)

A research bot that looks for repeated market behavior (funding extremes,
round numbers, weekend moves, liquidation rebounds), scores each idea,
backtests it against fake-event twins and hidden data, and paper-trades
only the rare strategy that passes every gate.

**Safety first:** this repo can never place a real order. There are no
exchange API keys, no private keys, and no live-trading code anywhere.
It uses public market data only (OKX public REST, no account needed).
The empty `STOP.flag` file in the root keeps the bot locked: scanner and
paper engine refuse to run while it exists. Only you remove it, manually,
when you want paper scanning/trading to run. If paper drawdown ever hits
5%, the risk wall recreates `STOP.flag` automatically.

## Install

You need Python 3.10+. The bot itself uses only the standard library.
Tests need pytest:

```bash
pip install -r requirements.txt
```

## Run the tests

```bash
python -m pytest tests/ -v
```

This checks every risk-wall block (per-trade, family, total, daily/weekly
locks, spread, drawdown STOP.flag), STOP.flag enforcement, stale-price
rejection (>60s), and duplicate order_id handling.

## Daily use

- Read `reports/brief.md` - the night-shift summary: what happened, what
  died, and at most 3 decisions that need you.
- `ideas/inbox.md` - new prediction cards from the scanner (max 4/day).
- `ideas/graveyard.md` - every failed idea with its cause of death.
  Buried ideas never come back under a new name.
- `reports/winners.csv` - strategies that passed ALL gates. Empty means
  the paper engine correctly takes no trades.

## Run pieces manually (paper mode)

```bash
python engines/scanner.py       # scan market, append idea cards (locked by STOP.flag)
python engines/backtest.py      # backtest locked strategies vs twins + hidden data
python engines/paper_engine.py  # paper loop status (winners.csv only, locked by STOP.flag)
python engines/night_shift.py   # write reports/brief.md
```

## Automation

GitHub Actions run the scanner every 2 hours and the night shift daily at
01:00 UTC, committing updated logs/ideas/brief. While `STOP.flag` exists
the scanner stays locked and writes nothing; the night-shift brief still
runs so you can see the state.

## Honest expectations

Most ideas fail testing - that is the point. The first research run
(2027-01-01) tested 4 strategies and all 4 died in the graveyard with
written causes. A strategy passing every gate is evidence worth a human
decision, never a profit guarantee. Real-money trading, if ever, is done
by the human personally, small, spot, no leverage, with a stop loss -
never by this repo.
