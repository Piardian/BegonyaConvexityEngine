"""Isolated fault-injection tests for Convexity recovery & supervisor."""
import json
import time
from pathlib import Path

from analytics.convexity_recovery_manager import ConvexityRecoveryManager
from analytics.convexity_supervisor import ConvexitySupervisor


def test_atomic_snapshot_and_idempotency(tmp_path: Path):
    mgr = ConvexityRecoveryManager(state_dir=str(tmp_path))
    state = mgr.load_snapshot()
    assert state["status"] == "INITIALIZED"
    state["recovery_generation"] = 1
    mgr.save_snapshot_atomic(state)
    reloaded = mgr.load_snapshot()
    assert reloaded["recovery_generation"] == 1

    assert mgr.append_event_idempotent("ev1", "SIGNAL", {"sym": "EURUSD"}) is True
    assert mgr.append_event_idempotent("ev1", "SIGNAL", {"sym": "EURUSD"}) is False


def test_corrupt_snapshot_quarantine(tmp_path: Path):
    (tmp_path / "snapshot.json").write_text("{corrupt_json", encoding="utf-8")
    mgr = ConvexityRecoveryManager(state_dir=str(tmp_path))
    state = mgr.load_snapshot()
    assert state["status"] == "RECOVERY_QUARANTINED"


def test_data_gap_recording(tmp_path: Path):
    mgr = ConvexityRecoveryManager(state_dir=str(tmp_path))
    state = mgr.load_snapshot()
    state = mgr.record_data_gap(state, "2026-12-09T00:00:00Z", "2026-12-09T01:00:00Z", "REBOOT")
    assert len(state["data_gaps"]) == 1


def test_frozen_hash_verification():
    mgr = ConvexityRecoveryManager(state_dir="state/convexity_oos_test_tmp")
    hashes = mgr.verify_frozen_hashes()
    assert all(hashes.values()), f"Hash mismatch: {hashes}"


def test_single_instance_lock_and_crash_loop(tmp_path: Path):
    sup = ConvexitySupervisor(state_dir=str(tmp_path))
    assert sup.acquire_lock() is True
    sup2 = ConvexitySupervisor(state_dir=str(tmp_path))
    assert sup2.acquire_lock() is False
    sup.release_lock()

    now = time.time()
    sup.crash_timestamps = [now - 10, now - 8, now - 6, now - 4, now - 2]
    assert sup.check_crash_loop(now) is True
