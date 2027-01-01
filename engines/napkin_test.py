"""Stage 02 - Lead Agent Gate (napkin test).

Score Cause/Timing/History/Room 0-3 each (max 12). Below 9/12 dies.
Survivors face a 10-minute napkin test on the FIRST 75% of history only:
20 recent matching events vs 20 similar ordinary control periods.
Pass: >=12/20 move as predicted AND median net move after fees > 0.
Every run (pass or fail) is logged to reports/napkin.md + reports/trials.csv.
"""
from __future__ import annotations

import csv
import os
import statistics
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEE_PCT = 0.0006  # 0.06% per side


def score_idea(cause, timing, history, room):
    parts = [cause, timing, history, room]
    if any(p < 0 or p > 3 for p in parts):
        raise ValueError("each score must be 0-3")
    return sum(parts)


def napkin_test(event_moves, control_moves, fee_pct=FEE_PCT):
    """event_moves/control_moves: signed % moves in predicted direction."""
    events = event_moves[-20:]
    controls = control_moves[-20:]
    net = [m - 2 * fee_pct for m in events]
    wins = sum(1 for m in net if m > 0)
    median_net = statistics.median(net) if net else 0.0
    median_control = statistics.median(controls) if controls else 0.0
    passed = (len(events) >= 20 and wins >= 12
              and median_net > 0 and median_net > median_control)
    return {"passed": passed, "wins": wins, "n_events": len(events),
            "median_net": median_net, "median_control": median_control}


def _append(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(text)


def _log_trial(idea_id, stage, result, detail):
    path = os.path.join(ROOT, "reports", "trials.csv")
    exists = os.path.exists(path) and os.path.getsize(path) > 0
    with open(path, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if not exists:
            w.writerow(["timestamp_utc", "idea_id", "stage", "result", "detail"])
        w.writerow([datetime.now(timezone.utc).isoformat(), idea_id,
                    stage, result, detail])


def evaluate_idea(idea_id, scores, event_moves, control_moves):
    """scores = (cause, timing, history, room). Returns verdict dict."""
    total = score_idea(*scores)
    if total < 9:
        reason = f"score {total}/12 below 9 - buried before napkin test"
        _append(os.path.join(ROOT, "ideas", "graveyard.md"),
                f"\n## {idea_id}\n- Cause of death: {reason}\n")
        _log_trial(idea_id, "scoring", "fail", reason)
        return {"idea_id": idea_id, "score": total, "passed": False,
                "reason": reason}
    result = napkin_test(event_moves, control_moves)
    detail = (f"score {total}/12, wins {result['wins']}/{result['n_events']}, "
              f"median net {result['median_net']:.4%}, "
              f"control median {result['median_control']:.4%}")
    _append(os.path.join(ROOT, "reports", "napkin.md"),
            f"\n## {idea_id} - {'PASS' if result['passed'] else 'FAIL'}\n- {detail}\n")
    _log_trial(idea_id, "napkin", "pass" if result["passed"] else "fail", detail)
    if result["passed"]:
        _append(os.path.join(ROOT, "ideas", "survivors.md"),
                f"\n## {idea_id}\n- {detail}\n- Next: Strategy Lab (backtest gates)\n")
    else:
        _append(os.path.join(ROOT, "ideas", "graveyard.md"),
                f"\n## {idea_id}\n- Cause of death: napkin test failed - {detail}\n")
    return {"idea_id": idea_id, "score": total, **result, "reason": detail}


if __name__ == "__main__":
    print("Napkin test module. Feed scored ideas via evaluate_idea(); "
          "research data = first 75% of history only, hidden 25% untouched.")
