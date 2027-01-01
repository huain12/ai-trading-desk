"""Stage 06 - Deterministic Risk Wall.

Pure plain Python. Zero AI/LLM calls. The AI layer must NEVER override
or modify this file. Every paper order must pass through check().
Paper trading only: this module never places real orders and holds no keys.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_STOP_FLAG = os.path.join(ROOT, "STOP.flag")
DEFAULT_RISK_LOG = os.path.join(ROOT, "reports", "risk.log")


@dataclass
class PaperOrder:
    order_id: str
    strategy_id: str
    family: str            # behavior family, e.g. "funding", "round_number"
    symbol: str
    direction: str         # "long" or "short"
    entry_price: float
    stop_price: float
    leverage: float = 1.0

    @property
    def risk_distance_pct(self) -> float:
        if self.entry_price <= 0:
            return 1.0
        return abs(self.entry_price - self.stop_price) / self.entry_price


@dataclass
class AccountState:
    balance: float = 1000.0          # pretend paper balance
    peak_balance: float = 1000.0
    open_trades: list = field(default_factory=list)  # dicts: family, risk_pct
    daily_pnl_pct: float = 0.0       # e.g. -0.008 = -0.8% today
    weekly_pnl_pct: float = 0.0

    @property
    def drawdown_pct(self) -> float:
        if self.peak_balance <= 0:
            return 0.0
        return max(0.0, (self.peak_balance - self.balance) / self.peak_balance)

    @property
    def total_open_risk_pct(self) -> float:
        return sum(t.get("risk_pct", 0.0) for t in self.open_trades)

    def family_open_risk_pct(self, family: str) -> float:
        return sum(t.get("risk_pct", 0.0) for t in self.open_trades
                   if t.get("family") == family)


class RiskWall:
    """Fixed limits. Same behavior family = one shared risk limit."""

    max_trade_risk_pct = 0.005       # 0.5% per trade
    max_family_risk_pct = 0.0075     # 0.75% combined per behavior family
    max_total_risk_pct = 0.015       # 1.5% total open risk
    max_open_trades = 4
    daily_loss_limit_pct = 0.01      # 1% daily loss -> lock new entries
    weekly_loss_limit_pct = 0.02     # 2% weekly loss -> lock new entries
    max_drawdown_stop_pct = 0.05     # 5% drawdown -> create STOP.flag
    max_spread_mult = 3.0            # skip if spread > 3x 7-day median

    def __init__(self, stop_flag_path=DEFAULT_STOP_FLAG, log_path=DEFAULT_RISK_LOG):
        self.stop_flag_path = stop_flag_path
        self.log_path = log_path

    def _log(self, order_id, approved, reason):
        if not self.log_path:
            return
        os.makedirs(os.path.dirname(self.log_path), exist_ok=True)
        ts = datetime.now(timezone.utc).isoformat()
        verdict = "APPROVED" if approved else "BLOCKED"
        with open(self.log_path, "a", encoding="utf-8") as fh:
            fh.write(f"{ts} {verdict} order={order_id} reason={reason}\n")

    def position_size(self, order: PaperOrder, state: AccountState) -> float:
        """Size so loss at stop = max_trade_risk_pct of balance. No leverage."""
        dist = order.risk_distance_pct
        if dist <= 0:
            return 0.0
        return (state.balance * self.max_trade_risk_pct) / (order.entry_price * dist)

    def check(self, order: PaperOrder, state: AccountState,
              spread_pct=None, median_spread_pct=None):
        """Return (approved: bool, reason: str, risk_pct: float)."""
        def block(reason):
            self._log(order.order_id, False, reason)
            return False, reason, 0.0

        if os.path.exists(self.stop_flag_path):
            return block("STOP.flag present - bot locked")
        if order.leverage != 1.0:
            return block("leverage not allowed (paper spot only)")
        if order.entry_price <= 0 or order.stop_price <= 0:
            return block("invalid entry/stop price")
        if order.direction not in ("long", "short"):
            return block("invalid direction")
        if order.direction == "long" and order.stop_price >= order.entry_price:
            return block("long stop must be below entry")
        if order.direction == "short" and order.stop_price <= order.entry_price:
            return block("short stop must be above entry")
        if state.drawdown_pct >= self.max_drawdown_stop_pct:
            # Emergency stop: create STOP.flag. Nothing may delete it in code;
            # only the human removes it manually after review.
            with open(self.stop_flag_path, "w", encoding="utf-8") as fh:
                fh.write("")
            return block("max drawdown 5% reached - STOP.flag created")
        if state.daily_pnl_pct <= -self.daily_loss_limit_pct:
            return block("daily loss limit 1% reached - entries locked today")
        if state.weekly_pnl_pct <= -self.weekly_loss_limit_pct:
            return block("weekly loss limit 2% reached - entries locked this week")
        if len(state.open_trades) >= self.max_open_trades:
            return block("max 4 open trades reached")
        if spread_pct is not None and median_spread_pct:
            if spread_pct > self.max_spread_mult * median_spread_pct:
                return block("spread > 3x 7-day median - skip entry")

        risk_pct = self.max_trade_risk_pct
        if risk_pct > self.max_trade_risk_pct:
            return block("per-trade risk above 0.5%")
        if state.family_open_risk_pct(order.family) + risk_pct > self.max_family_risk_pct:
            return block(f"family '{order.family}' risk cap 0.75% would be exceeded")
        if state.total_open_risk_pct + risk_pct > self.max_total_risk_pct:
            return block("total open risk cap 1.5% would be exceeded")

        self._log(order.order_id, True, "all risk checks passed")
        return True, "all risk checks passed", risk_pct
