# v5.54 — Release privilege isolation

- [x] Validate release tags before installation and reserve PyPI identity permissions for a separate publishing job.
- [x] Verify the scenarios with regression checks and strict OpenSpec validation.
- [x] Run pytest, Ruff, formatting and mypy.

Validation with an isolated home and localhost listeners — 2049 passed. Ruff, formatting, mypy and strict change validation passed.
