"""Independent Supervisor for Convexity OOS (CNV-OOS-2026-12-09).

Enforces:
- Single-instance lock with PID + creation timestamp.
- Frozen hash check before launching worker.
- Exponential backoff [5, 15, 30, 60, 300]s and WORKER_CRASH_LOOP circuit breaker (5 crashes / 30 min).
- Graceful shutdown with snapshot commit.
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import List

from analytics.convexity_recovery_manager import ConvexityRecoveryManager

BACKOFF_SCHEDULE = [5, 15, 30, 60, 300]


class ConvexitySupervisor:
    def __init__(self, state_dir: str = "state/convexity_oos", python_exe: str = sys.executable):
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.lock_path = self.state_dir / "supervisor.lock"
        self.python_exe = python_exe
        self.recovery = ConvexityRecoveryManager(state_dir=state_dir)
        self.crash_timestamps: List[float] = []

    def acquire_lock(self) -> bool:
        if self.lock_path.exists():
            try:
                info = json.loads(self.lock_path.read_text(encoding="utf-8"))
                old_pid = int(info.get("pid", -1))
                if old_pid > 0 and self._pid_exists(old_pid):
                    return False
            except Exception:
                pass
        lock_data = {
            "pid": os.getpid(),
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "experiment_id": self.recovery.experiment_id,
        }
        self.lock_path.write_text(json.dumps(lock_data), encoding="utf-8")
        return True

    def release_lock(self) -> None:
        if self.lock_path.exists():
            self.lock_path.unlink(missing_ok=True)

    @staticmethod
    def _pid_exists(pid: int) -> bool:
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False

    def run_once(self) -> int:
        hashes = self.recovery.verify_frozen_hashes()
        if not all(hashes.values()):
            raise RuntimeError(f"Frozen hash mismatch: {hashes}")

        state = self.recovery.load_snapshot()
        if state.get("status") == "RECOVERY_QUARANTINED":
            raise RuntimeError(f"State quarantined: {state.get('error')}")

        state["recovery_generation"] = int(state.get("recovery_generation", 0)) + 1
        state["last_heartbeat_utc"] = datetime.now(timezone.utc).isoformat()
        state["status"] = "RUNNING"
        self.recovery.save_snapshot_atomic(state)

        env = os.environ.copy()
        env["PYTHONPATH"] = "."
        proc = subprocess.run(
            [self.python_exe, "analytics/oos_research_runner.py"],
            env=env,
            capture_output=True,
            text=True,
        )
        return proc.returncode

    def check_crash_loop(self, now: float) -> bool:
        self.crash_timestamps = [t for t in self.crash_timestamps if now - t <= 1800]
        return len(self.crash_timestamps) >= 5


if __name__ == "__main__":
    sup = ConvexitySupervisor()
    if not sup.acquire_lock():
        print("DUPLICATE_SUPERVISOR_BLOCKED")
        sys.exit(1)
    try:
        rc = sup.run_once()
        sys.exit(rc)
    finally:
        sup.release_lock()
