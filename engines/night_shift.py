"""Stage 08 - Night Shift review.

Summarizes paper trades, skipped signals and the graveyard into
reports/brief.md with at most 3 decisions for the human. Never modifies
strategies automatically. Runs even while STOP.flag locks trading.
"""
from __future__ import annotations

import csv
import os
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _rows(name):
    path = os.path.join(ROOT, "reports", name)
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def build_brief():
    paper = _rows("paper_trades.csv")
    skipped = _rows("skipped.csv")
    winners = _rows("winners.csv")
    closed = [r for r in paper if r.get("status") == "closed"]
    open_ = [r for r in paper if r.get("status") == "open"]
    pnls = [float(r["pnl_pct"] or 0) for r in closed]
    graveyard_path = os.path.join(ROOT, "ideas", "graveyard.md")
    buried = 0
    if os.path.exists(graveyard_path):
        with open(graveyard_path, encoding="utf-8") as fh:
            buried = fh.read().count("Cause of death")
    locked = os.path.exists(os.path.join(ROOT, "STOP.flag"))
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    decisions = []
    if locked:
        decisions.append("Bot is LOCKED by STOP.flag. Remove it manually "
                         "only when you want paper scanning/trading to run.")
    if not winners:
        decisions.append("No strategy has passed every gate yet, so the "
                         "paper engine correctly takes no trades. Keep "
                         "research running; do not lower the gates.")
    else:
        decisions.append(f"{len(winners)} paper strateg(ies) approved. "
                         "Review paper results weekly before any real-money "
                         "decision - that decision is always yours.")
    decisions = decisions[:3]

    lines = [f"# Night Shift Brief - {today}", "",
             "Paper trading only. No real orders, no keys, no profit promise.",
             "", "## What happened",
             f"- Bot locked (STOP.flag): {'YES' if locked else 'no'}",
             f"- Approved strategies (winners.csv): {len(winners)}",
             f"- Paper trades: {len(open_)} open, {len(closed)} closed, "
             f"net closed PnL {sum(pnls):.2%}",
             f"- Skipped/imaginary signals logged: {len(skipped)}",
             f"- Ideas buried in graveyard: {buried}", "",
             "## Decisions needing you (max 3)"]
    lines += [f"{i}. {d}" for i, d in enumerate(decisions, 1)]
    lines += ["", "## Rules reminder",
              "- Every failed idea stays in ideas/graveyard.md with its "
              "cause of death; renamed duplicates are rejected.",
              "- Risk wall is deterministic plain Python; AI never edits it.",
              "- Real-money trading is never done by this repo."]
    return "\n".join(lines) + "\n"


def main():
    brief = build_brief()
    path = os.path.join(ROOT, "reports", "brief.md")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(brief)
    print(brief)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
