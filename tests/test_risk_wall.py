import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from risk.risk_wall import AccountState, PaperOrder, RiskWall


def wall(tmp_path):
    return RiskWall(stop_flag_path=str(tmp_path / "STOP.flag"),
                    log_path=str(tmp_path / "risk.log"))


def order(**kw):
    base = dict(order_id="o1", strategy_id="s1", family="funding",
                symbol="BTC-USDT-SWAP", direction="long",
                entry_price=100.0, stop_price=99.0)
    base.update(kw)
    return PaperOrder(**base)


def test_normal_order_approved(tmp_path):
    ok, reason, risk = wall(tmp_path).check(order(), AccountState())
    assert ok and risk == 0.005


def test_stop_flag_blocks(tmp_path):
    (tmp_path / "STOP.flag").write_text("")
    ok, reason, _ = wall(tmp_path).check(order(), AccountState())
    assert not ok and "STOP.flag" in reason


def test_leverage_blocked(tmp_path):
    ok, reason, _ = wall(tmp_path).check(order(leverage=5), AccountState())
    assert not ok and "leverage" in reason


def test_bad_stop_blocked(tmp_path):
    ok, _, _ = wall(tmp_path).check(order(stop_price=101.0), AccountState())
    assert not ok


def test_daily_loss_lock(tmp_path):
    ok, reason, _ = wall(tmp_path).check(
        order(), AccountState(daily_pnl_pct=-0.01))
    assert not ok and "daily" in reason


def test_weekly_loss_lock(tmp_path):
    ok, reason, _ = wall(tmp_path).check(
        order(), AccountState(weekly_pnl_pct=-0.02))
    assert not ok and "weekly" in reason


def test_max_open_trades(tmp_path):
    state = AccountState(open_trades=[
        {"family": f"f{i}", "risk_pct": 0.001} for i in range(4)])
    ok, reason, _ = wall(tmp_path).check(order(), state)
    assert not ok and "max 4" in reason


def test_same_family_cap_075(tmp_path):
    # One open trade in same family at 0.5% + new 0.5% = 1.0% > 0.75% cap.
    state = AccountState(open_trades=[{"family": "funding", "risk_pct": 0.005}])
    ok, reason, _ = wall(tmp_path).check(order(family="funding"), state)
    assert not ok and "family" in reason and "0.75%" in reason
    # Different family at same size is fine.
    ok2, _, _ = wall(tmp_path).check(order(family="weekend"), state)
    assert ok2


def test_total_risk_cap(tmp_path):
    state = AccountState(open_trades=[
        {"family": "a", "risk_pct": 0.0075},
        {"family": "b", "risk_pct": 0.0075}])
    ok, reason, _ = wall(tmp_path).check(order(family="c"), state)
    assert not ok and "total" in reason


def test_spread_skip(tmp_path):
    ok, reason, _ = wall(tmp_path).check(
        order(), AccountState(), spread_pct=0.01, median_spread_pct=0.002)
    assert not ok and "spread" in reason


def test_drawdown_creates_stop_flag(tmp_path):
    state = AccountState(balance=940.0, peak_balance=1000.0)
    ok, reason, _ = wall(tmp_path).check(order(), state)
    assert not ok and "drawdown" in reason
    assert (tmp_path / "STOP.flag").exists()


def test_decisions_logged(tmp_path):
    w = wall(tmp_path)
    w.check(order(), AccountState())
    w.check(order(order_id="o2", leverage=2), AccountState())
    log = (tmp_path / "risk.log").read_text()
    assert "APPROVED" in log and "BLOCKED" in log


def test_per_trade_risk_capped_at_half_percent(tmp_path):
    w = wall(tmp_path)
    state = AccountState(balance=1000.0)
    ok, _, risk = w.check(order(), state)
    assert ok and risk == 0.005
    qty = w.position_size(order(), state)
    loss_at_stop = qty * abs(order().entry_price - order().stop_price)
    assert loss_at_stop <= 1000.0 * 0.005 + 1e-9
    
