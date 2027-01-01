"""Locked rule strategies. Max 3 tunable parameters, rules fixed before
testing. A strategy is a signal generator over 1h candles:
candles = list of dicts {ts, open, high, low, close, volume, funding?}
signals = list of dicts {index, direction} (entry = next candle open).
"""
from __future__ import annotations


class BaseStrategy:
    strategy_id = "base"
    family = "base"
    params: dict = {}

    def __init__(self, **params):
        merged = dict(self.params)
        merged.update(params)
        if len(merged) > 3:
            raise ValueError("locked strategies allow max 3 tunable parameters")
        self.params = merged

    def signals(self, candles):
        raise NotImplementedError


class FundingExtremeFade(BaseStrategy):
    strategy_id = "funding_extreme_fade"
    family = "funding"
    params = {"threshold": 0.0003, "hold_hours": 8}

    def signals(self, candles):
        out = []
        for i, c in enumerate(candles):
            f = c.get("funding")
            if f is None:
                continue
            if f >= self.params["threshold"]:
                out.append({"index": i, "direction": "short"})
            elif f <= -self.params["threshold"]:
                out.append({"index": i, "direction": "long"})
        return out


class RoundNumberFade(BaseStrategy):
    strategy_id = "round_number_fade"
    family = "round_number"
    params = {"proximity_pct": 0.003, "hold_hours": 4}

    def signals(self, candles):
        out = []
        for i, c in enumerate(candles):
            price = c["close"]
            step = 10 ** max(0, len(str(int(price))) - 2)
            nearest = round(price / step) * step
            if nearest and abs(price - nearest) / price <= self.params["proximity_pct"]:
                out.append({"index": i,
                            "direction": "short" if price >= nearest else "long"})
        return out


class WeekendMomentum(BaseStrategy):
    strategy_id = "weekend_momentum"
    family = "weekend"
    params = {"move_pct": 0.01, "hold_hours": 12}

    def signals(self, candles):
        from datetime import datetime, timezone
        out = []
        for i in range(1, len(candles)):
            day = datetime.fromtimestamp(candles[i]["ts"], timezone.utc).weekday()
            if day < 5:  # Mon-Fri skip; weekend only
                continue
            move = candles[i]["close"] / candles[i - 1]["close"] - 1
            if abs(move) >= self.params["move_pct"]:
                out.append({"index": i,
                            "direction": "long" if move > 0 else "short"})
        return out


class LiquidationProxyRebound(BaseStrategy):
    strategy_id = "liquidation_proxy_rebound"
    family = "liquidation"
    params = {"wick_pct": 0.015, "hold_hours": 6}

    def signals(self, candles):
        out = []
        for i, c in enumerate(candles):
            body_low = min(c["open"], c["close"])
            body_high = max(c["open"], c["close"])
            if body_low and (body_low - c["low"]) / body_low >= self.params["wick_pct"]:
                out.append({"index": i, "direction": "long"})
            elif body_high and (c["high"] - body_high) / body_high >= self.params["wick_pct"]:
                out.append({"index": i, "direction": "short"})
        return out


ALL_STRATEGIES = [FundingExtremeFade, RoundNumberFade,
                  WeekendMomentum, LiquidationProxyRebound]
