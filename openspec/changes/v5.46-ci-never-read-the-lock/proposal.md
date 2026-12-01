# v5.46 — CI tested a dependency set nobody had pinned

## Why

v5.45 made `uv.lock` agree with `pyproject.toml`. It did not make anything
*use* the lock. `lint-and-test` still installs with
`pip install -e ".[dev,all]"`, which re-resolves every dependency from the
pyproject constraints at the moment the job runs — so the lock describes one
environment and CI tests another.

Measured, not assumed. Installing both ways from the same commit:

```
pip-resolved: 92   lock-resolved: 92
version disagreements: 50
  openai            pip=3.61.0       lock=3.8.0
  starlette         pip=1.10.0       lock=1.6.0
  python-dateutil   pip=4.0.0        lock=2.9.0.post0
  ast_serialize     pip=0.13.1       lock=0.9.0
  httpcore2         pip=2.17.0       lock=2.12.0
  typer             pip=0.29.3       lock=0.27.2
  ...44 more
only in pip install: ['tzdata']
only in lock:        ['six']
```

**50 of 92 packages differ**, and the transitive sets are not even the same
shape — `python-dateutil` 4.0 dropped its `six` dependency, so the two
environments disagree about which packages exist at all. The green tick on
every PR this project has merged refers to a set of versions that is not the
set the lock records.

## The audit and the alerts were looking at different things

Dependabot scans `uv.lock` — all 21 advisories cleared on December 1 were
raised against it. `pip-audit` in CI inspects the freshly pip-resolved
environment. So the two security surfaces this project runs disagree by
construction: Dependabot reports on versions CI never installs, and CI
audits versions no manifest pins.

That is the sharper end of the same defect. v5.45's out-of-scope note framed
this as tidiness ("one surface instead of two"); it is not. It means an
advisory can be open against the lock while CI's own audit reports clean,
which is the shape of the v5.30 incident — 27 advisories sitting behind a
surface the audit could not see.

## What

`lint-and-test` installs from the lock:

```yaml
- name: Install uv at the version pinned in pyproject
  run: |
    python -m pip install --upgrade pip
    python -m pip install "uv==$(python -c '...reads the dev extra...')"

- name: Check uv.lock matches pyproject.toml
  run: uv lock --check

- name: Install dependencies from the lock
  run: uv sync --all-extras --locked
```

and every tool step becomes `uv run <tool>`, so lint, types, tests and the
audit all run against the locked set.

`--all-extras` is exactly equivalent to today's `[dev,all]` in composition —
the extras are `dev`, `openai`, `mcp` and `all`, where `all` is
`openai + mcp`. The v5.30 audit surface is preserved package-for-package
(`mcp`, `starlette`, `cryptography`, `pyjwt`, `python-multipart`, `msgpack`
all verified present); only the versions change, from freshly-resolved to
locked.

## `test-windows` deliberately stays on pip

This is the real cost of the change, and it is worth stating rather than
discovering later. Installing from the lock means CI stops resolving fresh,
and a fresh resolution is an unintentional canary: it is what notices that a
brand-new upstream release breaks the project, days before any bump lands.

`test-windows` already runs only the suite, on `pip install -e ".[dev]"`. It
keeps doing exactly that, now as a deliberate fresh-resolution canary rather
than by omission. The project gets both properties — a reproducible
lock-pinned gate and an early warning on upstream breakage — without adding
a job.

## Out of scope

- **`install-test.yml`** — untouched. It builds a wheel and installs it with
  plain `pip` into a clean venv outside the source tree, which is the
  *end-user* path and must keep resolving the way a user's install does.
  Pinning it to the lock would make it stop testing the thing it exists for.
- **`publish.yml`** — builds and uploads a wheel; it does not resolve a test
  environment, so the drift this change closes does not apply to it.
