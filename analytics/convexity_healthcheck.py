"""Healthcheck for Convexity OOS Supervisor & Recovery State."""
import json
import sys
from pathlib import Path
from analytics.convexity_recovery_manager import ConvexityRecoveryManager


def run_healthcheck(state_dir: str = "state/convexity_oos") -> dict:
    mgr = ConvexityRecoveryManager(state_dir=state_dir)
    hashes = mgr.verify_frozen_hashes()
    snap = mgr.load_snapshot()
    return {
        "experiment_id": mgr.experiment_id,
        "hashes_ok": all(hashes.values()),
        "hashes": hashes,
        "snapshot_status": snap.get("status"),
        "recovery_generation": snap.get("recovery_generation"),
        "healthy": all(hashes.values()) and snap.get("status") != "RECOVERY_QUARANTINED",
    }


if __name__ == "__main__":
    res = run_healthcheck()
    print(json.dumps(res, indent=2))
    sys.exit(0 if res["healthy"] else 1)
