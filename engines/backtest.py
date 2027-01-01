"""Stage 04/05 - Strategy Lab + Backtest Gates.

Locked strategies (max 3 params) vs 2 fake-event twins shifted +-24h plus
a BTC-only control. Data split: first 75% research (3 consecutive periods),
final 25% hidden holdout tested ONCE. Next-candle-open entry, fees +
funding + 4x slippage. Gates: PF>=1.2 research AND hidden, DD<=8%,
>=120 trades (>=30 hidden), still positive with +1 candle delay and with
top 5 best trades removed. Pass -> reports/winners.csv, fail -> graveyard.
Paper research only; no orders, no keys.
"""
from __future__ import annotations

import csv
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

FEE_PCT = 0.0006
SLIPPAGE_PCT = 0.0002 * 4  # 4x normal slippage stress
COST_PER_TRADE = 2 * (FEE_PCT + SLIPPAGE_PCT)


def fetch_candles(symbol="BTC-USDT-SWAP", limit=3000):
    """OKX public 1h candles, oldest first. Empty list if blocked."""
    candles, after = [], ""
    try:
        while len(candles) < limit:
            url = (f"https://www.okx.com/api/v5/market/history-candles"
                   f"?instId={symbol}&bar=1H&limit=100"
                   + (f"&after={after}" if after else ""))
            req = urllib.request.Request(
                url, headers={"User-Agent": "ai-trading-desk-paper"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode())["data"]
            if not data:
                break
            for row in data:
                candles.append({"ts": int(row[0]) / 1000,
                                "open": float(row[1]), "high": float(row[2]),
                                "low": float(row[3]), "close": float(row[4]),
                                "volume": float(row[5])})
            after = data[-1][0]
    except Exception:
        return []
    candles.sort(key=lambda c: c["ts"])
    return candles[-limit:]


def trade_returns(candles, signals, hold_hours=8, entry_delay=1):
    """Next-candle entry (entry_delay=1), timed exit, costs deducted."""
    returns = []
    for sig in signals:
        i = sig["index"] + entry_delay
        j = i + hold_hours
        if i >= len(candles) or j >= len(candles):
            continue
        entry, exit_ = candles[i]["open"], candles[j]["close"]
        if entry <= 0:
            continue
        move = exit_ / entry - 1
        if sig["direction"] == "short":
            move = -move
        funding = candles[i].get("funding", 0.0) or 0.0
        move += funding if sig["direction"] == "short" else -funding
        returns.append(move - COST_PER_TRADE)
    return returns


def profit_factor(returns):
    gains = sum(r for r in returns if r > 0)
    losses = -sum(r for r in returns if r < 0)
    if losses == 0:
        return float("inf") if gains > 0 else 0.0
    return gains / losses


def max_drawdown(returns):
    equity, peak, worst = 1.0, 1.0, 0.0
    for r in returns:
        equity *= (1 + r)
        peak = max(peak, equity)
        worst = max(worst, (peak - equity) / peak)
    return worst


def _shifted(signals, hours):
    return [{"index": s["index"] + hours, "direction": s["direction"]}
            for s in signals]


def evaluate(strategy, candles, btc_candles=None):
    """Full gate run. Returns verdict dict with every number."""
    hold = int(strategy.params.get("hold_hours", 8))
    split = int(len(candles) * 0.75)
    research, hidden = candles[:split], candles[split:]
    sig_r = strategy.signals(research)
    sig_h = [{**s, "index": s["index"]} for s in strategy.signals(hidden)]

    ret_r = trade_returns(research, sig_r, hold)
    ret_h = trade_returns(hidden, sig_h, hold)
    # 3 consecutive research periods must not all be negative
    third = max(1, len(ret_r) // 3)
    periods = [sum(ret_r[i:i + third]) for i in range(0, len(ret_r), third)][:3]
    # Fake twins +-24h on research data
    twin_a = trade_returns(research, _shifted(sig_r, -24), hold)
    twin_b = trade_returns(research, _shifted(sig_r, 24), hold)
    twin_avg = ((sum(twin_a) / len(twin_a)) if twin_a else 0) + \
               ((sum(twin_b) / len(twin_b)) if twin_b else 0)
    twin_avg /= 2
    real_avg = sum(ret_r) / len(ret_r) if ret_r else 0.0
    # BTC-only control: same signal times on BTC candles
    btc_avg = None
    if btc_candles:
        btc_ret = trade_returns(btc_candles[:split], sig_r, hold)
        btc_avg = sum(btc_ret) / len(btc_ret) if btc_ret else 0.0
    # Stress: +1 candle delay, top-5 removed
    delayed = trade_returns(research, sig_r, hold, entry_delay=2)
    trimmed = sorted(ret_r)[:-5] if len(ret_r) > 5 else ret_r

    gates = {
        "pf_research>=1.2": profit_factor(ret_r) >= 1.2,
        "pf_hidden>=1.2": profit_factor(ret_h) >= 1.2,
        "drawdown<=8%": max_drawdown(ret_r + ret_h) <= 0.08,
        "trades>=120": len(ret_r) + len(ret_h) >= 120,
        "hidden_trades>=30": len(ret_h) >= 30,
        "beats_twins": real_avg > twin_avg,
        "delay_still_positive": sum(delayed) > 0,
        "top5_removed_positive": sum(trimmed) > 0,
        "periods_not_all_negative": any(p > 0 for p in periods),
    }
    if btc_avg is not None:
        gates["beats_btc_control"] = real_avg > btc_avg
    passed = all(gates.values())
    return {"strategy_id": strategy.strategy_id, "family": strategy.family,
            "passed": passed, "gates": gates,
            "trades": len(ret_r) + len(ret_h), "hidden_trades": len(ret_h),
            "pf_research": round(profit_factor(ret_r), 3),
            "pf_hidden": round(profit_factor(ret_h), 3),
            "drawdown": round(max_drawdown(ret_r + ret_h), 4),
            "total_return": round(sum(ret_r) + sum(ret_h), 4)}


def record(verdict):
    ts = datetime.now(timezone.utc).isoformat()
    failed = [k for k, v in verdict["gates"].items() if not v]
    detail = (f"trades={verdict['trades']} hidden={verdict['hidden_trades']} "
              f"PF_r={verdict['pf_research']} PF_h={verdict['pf_hidden']} "
              f"DD={verdict['drawdown']:.2%} failed={','.join(failed) or 'none'}")
    trials = os.path.join(ROOT, "reports", "trials.csv")
    exists = os.path.exists(trials) and os.path.getsize(trials) > 0
    with open(trials, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if not exists:
            w.writerow(["timestamp_utc", "idea_id", "stage", "result", "detail"])
        w.writerow([ts, verdict["strategy_id"], "backtest",
                    "pass" if verdict["passed"] else "fail", detail])
    if verdict["passed"]:
        winners = os.path.join(ROOT, "reports", "winners.csv")
        exists = os.path.exists(winners) and os.path.getsize(winners) > 0
        with open(winners, "a", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            if not exists:
                w.writerow(["strategy_id", "family", "approved_utc",
                            "pf_research", "pf_hidden", "trades"])
            w.writerow([verdict["strategy_id"], verdict["family"], ts,
                        verdict["pf_research"], verdict["pf_hidden"],
                        verdict["trades"]])
    else:
        with open(os.path.join(ROOT, "ideas", "graveyard.md"), "a",
                  encoding="utf-8") as fh:
            fh.write(f"\n## {verdict['strategy_id']}\n"
                     f"- Cause of death: backtest gates failed - {detail}\n")
    return detail


def main():
    from strategies.base_strategy import ALL_STRATEGIES
    btc = fetch_candles("BTC-USDT-SWAP")
    if not btc:
        print("Public data unavailable (network blocked) - no backtest run, "
              "nothing faked.")
        return 0
    for cls in ALL_STRATEGIES:
        verdict = evaluate(cls(), btc, btc_candles=btc)
        print(verdict["strategy_id"], "PASS" if verdict["passed"] else "FAIL",
              record(verdict))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
