# v5.45 — Tasks

## Code

- [x] `uv==0.13.10` in the `dev` extra of `pyproject.toml`, exact-pinned the
      way `ruff` is. Not `astral-sh/setup-uv` — a fourth third-party action
      in a workflow that SHA-pins the three it has, to run a file
      comparison.
- [x] `uv.lock` regenerated so it carries `uv` itself.
- [x] `Check uv.lock matches pyproject.toml` step in `lint-and-test`,
      placed immediately after `Install dependencies` so drift fails in
      seconds rather than after a full matrix run.

## Verified

- [x] **The gate catches the real failure mode.** pyproject moved to
      `ruff==0.17.5` against a lock at `0.17.6` → `uv lock --check` exits 1
      with `The lockfile at uv.lock needs to be updated`.
- [x] **The gate passes on a consistent tree** — `Resolved 97 packages`, no
      error, on restored `main` content (lock md5 verified identical to
      pre-experiment).
- [x] **`uv run` was confirmed to hide the drift locally**, which is the
      reason a CI gate is the right placement: it rewrote `uv.lock` and
      swapped the installed ruff with no prompt.
- [x] **The pinned uv is itself clean.** The first pin, `0.12.3`, carried
      PYSEC-2026-4321 and `pip-audit` failed the 3.13 job on it. Corrected
      to `0.13.10` and verified under `pip-audit` in an isolated venv
      *before* committing. Design amended: an exact pin means owning that
      version's advisories.
- [x] **No lock-format drift across the pin.** `uv.lock` written by 0.12.3,
      checked by 0.13.10 → `Resolved 98 packages`, exit 0. The design's
      unreproducible-failure worry is absent, tested not assumed.
- [x] **CI green on the PR, including the new step on all three Pythons.**
      Confirmed the step executed rather than assuming it from a green
      tick: `Run uv lock --check` → `Resolved 98 packages in 1ms` in the
      3.12 job log, 8/8 checks SUCCESS on `1b1f860`.

## Gates

- [x] `uv run pytest`
- [x] `uv run ruff check .` / `uv run ruff format --check .`
- [x] `uv run mypy src/`

## Docs

- [x] `openspec/project.md` — roadmap entry + test count.

## Out of scope (recorded)

- [ ] **CI installing from the lock** (`uv sync` rather than
      `pip install -e ".[dev,all]"`). The durable fix — one surface instead
      of two — but it changes what every job resolves, and the current pip
      path carries deliberate decisions: `install-test.yml` covers the clean
      no-extras install, and `[dev,all]` exists so `pip-audit` sees the
      optional surface after v5.30 found 27 advisories unseen behind a
      `[dev]`-only install. The gate closes the drift; it does not merge the
      surfaces.
- [ ] A pytest test parsing both files — would approximate uv's own
      comparison and could disagree with it, for no added coverage.
