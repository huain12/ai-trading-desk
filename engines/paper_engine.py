"""Stage 07 - 24/7 Paper Execution Loop.

PAPER ONLY. No real orders, no API keys, ever. Loads ONLY strategies from
reports/winners.csv. Every signal is recorded: taken trades in
reports/paper_trades.csv, expired/blocked signals as imaginary trades in
reports/skipped.csv (they never affect the paper balance).
"""
from __future__ import annotations

import csv
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from risk.risk_wall import AccountState, PaperOrder, RiskWall  # noqa: E402

WINNERS = os.path.join(ROOT, "reports", "winners.csv")
PAPER_TRADES = os.path.join(ROOT, "reports", "paper_trades.csv")
SKIPPED = os.path.join(ROOT, "reports", "skipped.csv")
STOP_FLAG = os.path.join(ROOT, "STOP.flag")
MAX_PRICE_AGE_SEC = 60

PAPER_FIELDS = ["order_id", "strategy_id", "family", "symbol", "direction",
                "entry_price", "stop_price", "target_price", "risk_pct",
                "status", "pnl_pct", "opened_utc"]
SKIPPED_FIELDS = ["order_id", "strategy_id", "symbol", "direction",
                  "entry_price", "reason", "imaginary_pnl_pct", "recorded_utc"]


def is_stale(price_ts, now=None, max_age=MAX_PRICE_AGE_SEC):
    """True if price is older than max_age seconds (default 60s)."""
    now = time.time() if now is None else now
    return (now - price_ts) > max_age


def load_winners(path=WINNERS):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return [row for row in csv.DictReader(fh) if row.get("strategy_id")]


def _read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _append_csv(path, fields, row):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    exists = os.path.exists(path) and os.path.getsize(path) > 0
    with open(path, "a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        if not exists:
            writer.writeheader()
        writer.writerow({k: row.get(k, "") for k in fields})


def known_order_ids(paper_path=PAPER_TRADES, skipped_path=SKIPPED):
    ids = {r["order_id"] for r in _read_csv(paper_path) if r.get("order_id")}
    ids |= {r["order_id"] for r in _read_csv(skipped_path) if r.get("order_id")}
    return ids


def strategy_paused(strategy_id, paper_path=PAPER_TRADES):
    """Auto-pause: after 20 closed trades, win rate <50% AND net avg <0."""
    closed = [r for r in _read_csv(paper_path)
              if r.get("strategy_id") == strategy_id and r.get("status") == "closed"]
    if len(closed) < 20:
        return False
    pnls = [float(r["pnl_pct"] or 0) for r in closed[-20:]]
    win_rate = sum(1 for p in pnls if p > 0) / len(pnls)
    net_avg = sum(pnls) / len(pnls)
    return win_rate < 0.5 and net_avg < 0


def process_signal(signal, state=None, risk_wall=None, now=None,
                   paper_path=PAPER_TRADES, skipped_path=SKIPPED,
                   winners_path=WINNERS, stop_flag_path=STOP_FLAG):
    """Process one signal dict. Returns (action, reason).

    signal keys: order_id, strategy_id, family, symbol, direction,
    entry_price, stop_price, target_price, price_ts (epoch),
    window_start/window_end (epoch, optional), spread_pct,
    median_spread_pct (optional).
    """
    state = state or AccountState()
    now = time.time() if now is None else now
    risk_wall = risk_wall or RiskWall(stop_flag_path=stop_flag_path)

    def skip(reason):
        _append_csv(skipped_path, SKIPPED_FIELDS, {
            "order_id": signal["order_id"], "strategy_id": signal["strategy_id"],
            "symbol": signal["symbol"], "direction": signal["direction"],
            "entry_price": signal["entry_price"], "reason": reason,
            "imaginary_pnl_pct": "", "recorded_utc": int(now)})
        return "skipped", reason

    if signal["order_id"] in known_order_ids(paper_path, skipped_path):
        return "duplicate", "order_id already recorded - no double fill"
    if os.path.exists(stop_flag_path):
        return skip("STOP.flag present - bot locked")
    winners = {w["strategy_id"] for w in load_winners(winners_path)}
    if signal["strategy_id"] not in winners:
        return skip("strategy not in winners.csv - not approved")
    if strategy_paused(signal["strategy_id"], paper_path):
        return skip("strategy auto-paused (20 trades, win<50%, net negative)")
    if is_stale(signal["price_ts"], now=now):
        return skip("stale price >60s - entries paused")
    ws, we = signal.get("window_start"), signal.get("window_end")
    if ws is not None and we is not None and not (ws <= now <= we):
        return skip("signal outside its time window - expired")

    order = PaperOrder(
        order_id=signal["order_id"], strategy_id=signal["strategy_id"],
        family=signal["family"], symbol=signal["symbol"],
        direction=signal["direction"], entry_price=float(signal["entry_price"]),
        stop_price=float(signal["stop_price"]),
        leverage=float(signal.get("leverage", 1.0)))
    approved, reason, risk_pct = risk_wall.check(
        order, state, spread_pct=signal.get("spread_pct"),
        median_spread_pct=signal.get("median_spread_pct"))
    if not approved:
        return skip(f"risk wall blocked: {reason}")

    _append_csv(paper_path, PAPER_FIELDS, {
        "order_id": order.order_id, "strategy_id": order.strategy_id,
        "family": order.family, "symbol": order.symbol,
        "direction": order.direction, "entry_price": order.entry_price,
        "stop_price": order.stop_price,
        "target_price": signal.get("target_price", ""),
        "risk_pct": risk_pct, "status": "open", "pnl_pct": "",
        "opened_utc": int(now)})
    return "taken", reason


def main():
    if os.path.exists(STOP_FLAG):
        print("STOP.flag present - paper engine locked. "
              "Remove STOP.flag manually only after human review.")
        return 0
    winners = load_winners()
    if not winners:
        print("winners.csv empty - no approved strategies, no paper trades. "
              "This is correct until a strategy passes every gate.")
        return 0
    print(f"{len(winners)} approved paper strategies loaded. "
          "Signals arrive from engines/scanner.py; each is risk-checked "
          "and logged taken/skipped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
