# CONVEXITY RESILIENCE REPORT

- **Classification**: `RESILIENT_GROSS_ONLY_COLLECTION_READY`
- **Experiment ID**: `CNV-OOS-2026-12-09`
- **Frozen Hashes Verified**:
  - `analytics/causal_convexity_harness.py`: `c6efea698535159e`
  - `engine/trend_detector.py`: `9315120082282360`
  - `config/convexity_config.json`: `19962c8f127328c4`
- **Recovery Architecture**:
  - `analytics/convexity_recovery_manager.py` (atomic `fsync` snapshots, idempotent JSONL event log, `DATA_GAP` tracking, quarantine on corrupt state)
  - `analytics/convexity_supervisor.py` (single-instance lock, exponential backoff `[5, 15, 30, 60, 300]`, 5-crash/30m `WORKER_CRASH_LOOP` circuit breaker)
  - `analytics/convexity_healthcheck.py`
  - `scripts/convexity_launcher.ps1`
- **Windows Task Scheduler**: `ConvexityOOS_20261209` registered (`State: Ready`, `MultipleInstances: IgnoreNew`, `StartWhenAvailable: True`, `AtLogOn`).
- **Physical Reboot Note**: Physical Windows reboot was not executed in this session; recovery was verified via `pytest tests/test_convexity_recovery.py` (5/5 passed) and Task Scheduler registration check.
