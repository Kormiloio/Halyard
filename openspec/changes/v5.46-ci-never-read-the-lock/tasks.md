# v5.46 — Tasks

## Code

- [x] Bootstrap step installing uv at the version read from
      `pyproject.toml`'s `dev` extra — not a hard-coded version, which
      would re-create v5.45's two-surfaces defect in a new location.
- [x] `uv sync --all-extras --locked` replaces
      `pip install -e ".[dev,all]"` in `lint-and-test`.
- [x] Every tool step runs via `uv run` so lint, types, tests and the audit
      all see the locked set.
- [x] The `setuptools` upgrade and its comment removed — a uv venv has no
      setuptools, so PYSEC-2026-3447 cannot apply.
- [x] `uv lock --check` retained ahead of the sync (named failure,
      independent of the `--locked` flag staying put).
- [x] `test-windows` left on pip, with a comment recording it as the
      deliberate fresh-resolution canary.

## Verified

- [x] **The drift is real and measured** — 50 of 92 packages differ between
      the pip-resolved and locked sets, with different transitive shapes
      (`six` vs `tzdata`).
- [x] **The v5.30 audit surface survives** — `mcp`, `starlette`,
      `cryptography`, `pyjwt`, `python-multipart`, `msgpack` all present
      under `--all-extras`; extras compose identically to `[dev,all]`.
- [x] **halyard stays editable** under `uv sync`, so `pip-audit
      --skip-editable` keeps skipping it (`direct_url.json` shows
      `"editable": true`).
- [x] **The bootstrap fails loudly** if the pin is removed —
      `StopIteration`, non-zero exit, not a silent fall back to latest.
- [x] **CI green, with evidence it installed the locked set** — not
      inferred from a green tick, which a job re-resolving freshly would
      also produce. From the 3.12 job log on `4c1c5e0`:
      `Bootstrapping uv==0.13.10`, `Resolved 98 packages` twice (check +
      sync), `Installed 94 packages`, and the installed versions are the
      locked ones, not what pip would have picked:

      ```
      + openai==3.8.0            (pip resolves 3.61.0)
      + starlette==1.6.0         (pip resolves 1.10.0)
      + python-dateutil==2.9.0.post0  (pip resolves 4.0.0)
      + six==1.17.0              (exists only in the lock)
      tzdata                     absent (pip-only)
      ```

      `2010 passed in 125.42s` under `uv run`, `pip-audit` clean with
      halyard still skipped as editable. 8/8 checks SUCCESS.

## Gates

Run as the migrated workflow runs them, exit codes captured without a pipe
in the way (`| tail` returns tail's status, not the command's):

- [x] `uv lock --check` → 0; `uv sync --all-extras --locked` → 0
- [x] `uv run pytest --cov=halyard --cov-report=term-missing` →
      `2010 passed, 13 warnings in 91.16s`, TOTAL coverage 84%
- [x] `uv run pytest`
- [x] `uv run ruff check .` / `uv run ruff format --check .`
- [x] `uv run mypy src/`
- [x] `uv run pip-audit --skip-editable`

## Docs

- [x] `openspec/project.md` — roadmap entry + test count.

## Out of scope (recorded)

- [ ] `install-test.yml` — the end-user wheel path, which must keep
      resolving the way a user's `pip install` does.
- [ ] `publish.yml` — builds and uploads; resolves no test environment.
