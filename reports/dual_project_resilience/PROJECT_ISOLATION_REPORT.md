# PROJECT ISOLATION REPORT

- **Convexity (`begonya_convexity_engine`)**: Uses isolated state (`state/convexity_oos/`), isolated logs (`logs/convexity_oos_supervisor/`), and dedicated Scheduled Task `ConvexityOOS_20261209`.
- **Existing Daemons**: `lifecycle_daemon.py` (PID 6492), `Begonya`, `Begonya00`, `Reading`, and `Pragma` processes were left completely untouched.
