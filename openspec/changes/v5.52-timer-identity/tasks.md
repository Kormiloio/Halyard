# v5.52 — Timer identity

- [x] Bind Hub retries and local fallback to the original timer and serialize cross-project changes to the active file.
- [x] Verify the scenarios with regression checks and strict OpenSpec validation.
- [x] Run pytest, Ruff, formatting and mypy.

Validation with an isolated home and localhost listeners — 2,041 passed initially. The one failing dashboard test used a mock without an identity. After switching to the real legacy reader, all 22 targeted tests passed. Ruff, formatting, mypy and strict change validation passed.
