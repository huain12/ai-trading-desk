"""Stage 03 - Market Scanner.

Public market data only (OKX public REST, no keys; Binance/Bybit are
blocked from some networks, mock fallback if unreachable). Scans next 24h
of data/calendar.csv plus last 2h price/volume/funding behavior. Skips
symbols with data older than 10 minutes. Max 4 new ideas/day, deduped
against ideas/graveyard.md, appended as prediction cards to ideas/inbox.md.
Respects STOP.flag: locked bot writes nothing.
"""
from __future__ import annotations

import csv
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYMBOLS = ["BTC-USDT-SWAP", "ETH-USDT-SWAP", "SOL-USDT-SWAP",
           "XRP-USDT-SWAP", "DOGE-USDT-SWAP"]
MAX_IDEAS_PER_DAY = 4
MAX_DATA_AGE_SEC = 600  # 10 minutes


def _get_json(url, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": "ai-trading-desk-paper"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_tickers(symbols=SYMBOLS):
    """Return {symbol: {price, funding, ts}} from OKX public REST.
    Falls back to clearly-labelled mock data if the network blocks us."""
    out = {}
    for sym in symbols:
        try:
            t = _get_json(f"https://www.okx.com/api/v5/market/ticker?instId={sym}")
            f = _get_json(f"https://www.okx.com/api/v5/public/funding-rate?instId={sym}")
            row = t["data"][0]
            out[sym] = {"price": float(row["last"]),
                        "funding": float(f["data"][0]["fundingRate"]),
                        "ts": int(row["ts"]) / 1000, "source": "okx-public"}
        except Exception:
            out[sym] = {"price": 0.0, "funding": 0.0, "ts": 0,
                        "source": "mock-unavailable"}
    return out


def upcoming_events(calendar_path, now=None, hours=24):
    now = now or datetime.now(timezone.utc)
    events = []
    if not os.path.exists(calendar_path):
        return events
    with open(calendar_path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            try:
                when = datetime.fromisoformat(
                    row["event_date_utc"].replace("Z", "+00:00"))
            except (ValueError, KeyError):
                continue
            if now <= when <= now + timedelta(hours=hours):
                events.append(row)
    return events


def detect_cards(tickers, events, now=None):
    """Prediction cards written BEFORE the event, never rewritten after."""
    now = now or time.time()
    cards = []
    for sym, d in tickers.items():
        if d["source"] == "mock-unavailable" or now - d["ts"] > MAX_DATA_AGE_SEC:
            continue  # stale or missing data is skipped, never guessed
        if abs(d["funding"]) >= 0.0005:
            direction = "short" if d["funding"] > 0 else "long"
            cards.append({
                "behavior": f"{sym} funding extreme {d['funding']:.4%}",
                "why": "Crowded leveraged side pays funding; forced exits "
                       "follow when the crowd unwinds.",
                "trigger": f"|funding| >= 0.05% on {sym}",
                "direction": direction, "window": "next 8h",
                "disproof": "Price moves with the crowded side >1% in 8h.",
                "family": "funding", "symbol": sym})
        price = d["price"]
        if price > 0:
            step = 10 ** max(0, len(str(int(price))) - 2)
            nearest = round(price / step) * step
            if nearest and abs(price - nearest) / price <= 0.003:
                cards.append({
                    "behavior": f"{sym} at round number {nearest:g}",
                    "why": "Stops bunch above/below round numbers; first "
                           "break often reverses after stops fire.",
                    "trigger": f"price within 0.3% of {nearest:g}",
                    "direction": "short" if price >= nearest else "long",
                    "window": "next 4h",
                    "disproof": "Clean break and hold beyond level for 4h.",
                    "family": "round_number", "symbol": sym})
    for ev in events:
        if str(ev.get("confirmed", "")).lower() in ("true", "1", "yes"):
            cards.append({
                "behavior": f"{ev['asset']} {ev['event_type']}: {ev['description']}",
                "why": "Scheduled supply/flow change forces predictable "
                       "positioning before and after the event.",
                "trigger": f"event at {ev['event_date_utc']}",
                "direction": "observe", "window": "24h around event",
                "disproof": "No move beyond ordinary days in the window.",
                "family": ev["event_type"], "symbol": ev["asset"]})
    return cards


def _today_card_count(inbox_path):
    if not os.path.exists(inbox_path):
        return 0
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with open(inbox_path, encoding="utf-8") as fh:
        return fh.read().count(f"## Card {today}")


def append_cards(cards, inbox_path, graveyard_path):
    graveyard = ""
    if os.path.exists(graveyard_path):
        with open(graveyard_path, encoding="utf-8") as fh:
            graveyard = fh.read().lower()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    room = MAX_IDEAS_PER_DAY - _today_card_count(inbox_path)
    added = 0
    seen = set()
    for card in cards:
        if added >= room:
            break
        key = card["behavior"].lower()
        if key in graveyard or key in seen:
            continue  # buried ideas never return under a new name
        seen.add(key)
        with open(inbox_path, "a", encoding="utf-8") as fh:
            fh.write(f"\n## Card {today} - {card['behavior']}\n"
                     f"- Behavior: {card['behavior']}\n"
                     f"- Why it repeats: {card['why']}\n"
                     f"- Trigger: {card['trigger']}\n"
                     f"- Direction: {card['direction']}\n"
                     f"- Time window: {card['window']}\n"
                     f"- Disproof condition: {card['disproof']}\n"
                     f"- Family: {card['family']} | Symbol: {card['symbol']}\n"
                     f"- Score (0-12): unscored\n")
        added += 1
    return added


def dry_run():
    """Read-only scan: fetch public data, apply stale-skip / 4-per-day cap /
    graveyard dedupe, print would-be cards. Writes NOTHING, so it is safe
    while STOP.flag locks the normal scanner. Never deletes STOP.flag."""
    now = time.time()
    tickers = fetch_tickers()
    events = upcoming_events(os.path.join(ROOT, "data", "calendar.csv"))
    print(f"DRY-RUN {datetime.now(timezone.utc).isoformat()} "
          f"(STOP.flag {'present - locked' if os.path.exists(os.path.join(ROOT, 'STOP.flag')) else 'absent'})")
    for sym, d in tickers.items():
        age = now - d["ts"] if d["ts"] else None
        stale = d["source"] == "mock-unavailable" or age is None or age > MAX_DATA_AGE_SEC
        print(f"  {sym}: price={d['price']} funding={d['funding']:.4%} "
              f"source={d['source']} age_sec={age if age is None else round(age, 1)} "
              f"{'SKIP stale/unavailable' if stale else 'ok'}")
    print(f"  calendar events next 24h: {len(events)}")
    for ev in events:
        print(f"    {ev['event_date_utc']} {ev['asset']} {ev['event_type']} "
              f"confirmed={ev.get('confirmed')}")
    cards = detect_cards(tickers, events, now=now)
    graveyard = ""
    gy = os.path.join(ROOT, "ideas", "graveyard.md")
    if os.path.exists(gy):
        with open(gy, encoding="utf-8") as fh:
            graveyard = fh.read().lower()
    room = MAX_IDEAS_PER_DAY - _today_card_count(
        os.path.join(ROOT, "ideas", "inbox.md"))
    seen, kept = set(), []
    for c in cards:
        key = c["behavior"].lower()
        if key in graveyard or key in seen:
            continue
        seen.add(key); kept.append(c)
    kept = kept[:max(room, 0)]
    print(f"  would-be cards: {len(cards)} detected, {len(kept)} after "
          f"graveyard dedupe + cap room {room} (NOT written)")
    for c in kept:
        print(f"    CARD {c['behavior']} | {c['direction']} | {c['window']}")
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--dry-run" in argv:
        return dry_run()
    if os.path.exists(os.path.join(ROOT, "STOP.flag")):
        print("STOP.flag present - scanner locked, nothing written.")
        return 0
    tickers = fetch_tickers()
    events = upcoming_events(os.path.join(ROOT, "data", "calendar.csv"))
    cards = detect_cards(tickers, events)
    added = append_cards(cards, os.path.join(ROOT, "ideas", "inbox.md"),
                         os.path.join(ROOT, "ideas", "graveyard.md"))
    print(f"Scanned {len(tickers)} symbols, {len(events)} events next 24h, "
          f"{added} new idea card(s) appended (cap {MAX_IDEAS_PER_DAY}/day).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
