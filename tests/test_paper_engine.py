import csv
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engines.paper_engine import is_stale, process_signal
from risk.risk_wall import AccountState, RiskWall


def setup_files(tmp_path, winners=("s1",)):
    winners_path = tmp_path / "winners.csv"
    with open(winners_path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["strategy_id", "family", "approved_utc",
                    "pf_research", "pf_hidden", "trades"])
        for s in winners:
            w.writerow([s, "funding", "2027-01-01", 1.5, 1.4, 200])
    return {
        "paper_path": str(tmp_path / "paper_trades.csv"),
        "skipped_path": str(tmp_path / "skipped.csv"),
        "winners_path": str(winners_path),
        "stop_flag_path": str(tmp_path / "STOP.flag"),
    }


def signal(**kw):
    base = dict(order_id="ord-1", strategy_id="s1", family="funding",
                symbol="BTC-USDT-SWAP", direction="long",
                entry_price=100.0, stop_price=99.0, target_price=102.0,
                price_ts=time.time())
    base.update(kw)
    return base


def run(tmp_path, sig, state=None, **kw):
    paths = setup_files(tmp_path, **kw)
    wall = RiskWall(stop_flag_path=paths["stop_flag_path"],
                    log_path=str(tmp_path / "risk.log"))
    return process_signal(sig, state=state or AccountState(),
                          risk_wall=wall, **paths), paths


def test_stale_price_rejected(tmp_path):
    assert is_stale(time.time() - 61)
    assert not is_stale(time.time() - 10)
    (action, reason), _ = run(tmp_path, signal(price_ts=time.time() - 3600))
    assert action == "skipped" and "stale" in reason


def test_stop_flag_enforced(tmp_path):
    paths = setup_files(tmp_path)
    open(paths["stop_flag_path"], "w").close()
    wall = RiskWall(stop_flag_path=paths["stop_flag_path"],
                    log_path=str(tmp_path / "risk.log"))
    action, reason = process_signal(signal(), risk_wall=wall, **paths)
    assert action == "skipped" and "STOP.flag" in reason


def test_unapproved_strategy_skipped(tmp_path):
    (action, reason), _ = run(tmp_path, signal(strategy_id="unknown"))
    assert action == "skipped" and "winners.csv" in reason


def test_valid_signal_taken_and_logged(tmp_path):
    (action, _), paths = run(tmp_path, signal())
    assert action == "taken"
    with open(paths["paper_path"]) as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 1 and rows[0]["order_id"] == "ord-1"
    assert rows[0]["status"] == "open"


def test_duplicate_order_id_no_double_fill(tmp_path):
    paths = setup_files(tmp_path)
    wall = RiskWall(stop_flag_path=paths["stop_flag_path"],
                    log_path=str(tmp_path / "risk.log"))
    first, _ = process_signal(signal(), risk_wall=wall, **paths)
    second, reason = process_signal(signal(), risk_wall=wall, **paths)
    assert first == "taken"
    assert second == "duplicate" and "double fill" in reason
    with open(paths["paper_path"]) as fh:
        assert len(list(csv.DictReader(fh))) == 1


def test_expired_window_skipped_imaginary(tmp_path):
    now = time.time()
    (action, reason), paths = run(
        tmp_path, signal(window_start=now - 7200, window_end=now - 3600))
    assert action == "skipped" and "window" in reason
    with open(paths["skipped_path"]) as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 1  # imaginary trade recorded, balance untouched


def test_risk_wall_block_goes_to_skipped(tmp_path):
    state = AccountState(open_trades=[{"family": "funding", "risk_pct": 0.005}])
    (action, reason), _ = run(tmp_path, signal(), state=state)
    assert action == "skipped" and "risk wall" in reason
