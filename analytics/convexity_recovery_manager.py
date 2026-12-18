"""Crash-safe Recovery Manager for Convexity OOS (CNV-OOS-2026-12-09).

Provides:
- Atomic snapshot writes with os.fsync (never deletes old valid snapshot before new one commits).
- Append-only event log with idempotency key (experiment_id + run_id + event_id).
- Frozen source/config hash verification.
- DATA_GAP recording across restarts/shutdowns.
"""
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional, Set


EXPECTED_HASHES = {
    "analytics/causal_convexity_harness.py": "c6efea698535159e",
    "engine/trend_detector.py": "9315120082282360",
    "config/convexity_config.json": "19962c8f127328c4",
}


def compute_sha256_prefix(path: Path, length: int = 16) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:length]


class ConvexityRecoveryManager:
    def __init__(
        self,
        state_dir: str = "state/convexity_oos",
        experiment_id: str = "CNV-OOS-2026-12-09",
        run_id: str = "run_001",
    ):
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.experiment_id = experiment_id
        self.run_id = run_id
        self.snapshot_path = self.state_dir / "snapshot.json"
        self.event_log_path = self.state_dir / "event_log.jsonl"
        self.seen_keys: Set[str] = set()

    def verify_frozen_hashes(self, root: Path = Path(".")) -> Dict[str, bool]:
        results = {}
        for rel, expected in EXPECTED_HASHES.items():
            p = root / rel
            if not p.exists():
                results[rel] = False
            else:
                results[rel] = compute_sha256_prefix(p) == expected
        return results

    def load_snapshot(self) -> Dict:
        if not self.snapshot_path.exists():
            return {
                "experiment_id": self.experiment_id,
                "run_id": self.run_id,
                "recovery_generation": 0,
                "last_committed_event_id": None,
                "last_processed_candle_ts": None,
                "active_shadow_trades": {},
                "completed_trade_ids": [],
                "data_gaps": [],
                "status": "INITIALIZED",
            }
        try:
            data = json.loads(self.snapshot_path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or "experiment_id" not in data:
                raise ValueError("Invalid snapshot schema")
            return data
        except Exception as exc:
            return {"status": "RECOVERY_QUARANTINED", "error": str(exc)}

    def save_snapshot_atomic(self, state: Dict) -> None:
        tmp_path = self.state_dir / "snapshot.json.tmp"
        payload = json.dumps(state, indent=2)
        with open(tmp_path, "w", encoding="utf-8") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, self.snapshot_path)

    def append_event_idempotent(self, event_id: str, event_type: str, payload: Dict) -> bool:
        idem_key = f"{self.experiment_id}:{self.run_id}:{event_id}"
        if idem_key in self.seen_keys:
            return False
        if self.event_log_path.exists():
            for line in self.event_log_path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                try:
                    rec = json.loads(line)
                    if rec.get("idempotency_key") == idem_key:
                        self.seen_keys.add(idem_key)
                        return False
                except json.JSONDecodeError:
                    continue

        record = {
            "idempotency_key": idem_key,
            "experiment_id": self.experiment_id,
            "run_id": self.run_id,
            "event_id": event_id,
            "event_type": event_type,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "payload": payload,
        }
        with open(self.event_log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
            f.flush()
            os.fsync(f.fileno())
        self.seen_keys.add(idem_key)
        return True

    def record_data_gap(self, state: Dict, gap_start: str, gap_end: str, reason: str) -> Dict:
        gap = {"start_utc": gap_start, "end_utc": gap_end, "reason": reason}
        state.setdefault("data_gaps", []).append(gap)
        self.append_event_idempotent(
            event_id=f"gap_{gap_start}_{gap_end}",
            event_type="DATA_GAP",
            payload=gap,
        )
        self.save_snapshot_atomic(state)
        return state
