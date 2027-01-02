# v5.58 — Hub timer start recovery

- [x] Reconcile delayed Hub starts and local fallback by request ID under the active timer lock.
- [x] Verify the scenarios with regression checks and strict OpenSpec validation (39 items passed).
- [x] Run pytest (2,070 passed), Ruff lint and formatting, and mypy.
- [x] Reproduce the original TimerAlreadyRunning traceback with a stale probe and a missing probe response before applying the fix.
- [x] Verify that a delayed Hub request adopts a matching local start, and that independent commands still conflict.
- [x] Cover malformed IDs, directory mismatches, concurrent replay, receipt eviction and replay after stop.
- [x] Run both the original Hub status test and the delayed TCP regression five times each with temporary state and the production timeout.
