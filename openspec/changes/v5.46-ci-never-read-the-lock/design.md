# v5.46 — Design

## Bootstrapping uv without re-creating the problem

`uv sync` needs uv, and uv cannot come from the lock it is about to install.
Something outside the lock has to supply it, and the obvious options both
fail the test this change exists to enforce:

- `pip install uv==0.13.10` in the workflow hard-codes a version that must
  agree with `pyproject.toml`'s pin. That is two places holding one fact —
  the exact defect v5.45 closed, re-introduced one change later in a new
  location.
- `astral-sh/setup-uv` with a `version:` input has the same duplication,
  plus a fourth third-party action in a workflow whose header explains why
  it SHA-pins the three it has.

So the bootstrap reads the pin from `pyproject.toml` instead:

```
python -m pip install "uv==$(python -c 'import tomllib; ...')"
```

One source of truth, no new action, and `tomllib` is stdlib on every Python
in the matrix (3.11+). If the pin is ever removed, the `next()` raises
`StopIteration` and the step exits non-zero — verified, because a bootstrap
that silently falls back to "latest" would quietly undo the determinism
this change is for.

This amends v5.45's reasoning rather than contradicting it. That change
argued against `setup-uv` because the gate needed "a version comparison, not
a new trust surface". uv's role is now larger — it installs everything — so
the question deserved re-asking. The answer did not change, and the reason
is stronger: the action would duplicate the pin.

## Why `uv lock --check` stays, although `--locked` subsumes it

`uv sync --locked` fails if the lock does not match `pyproject.toml`, so the
explicit gate added in v5.45 is now redundant on its face. It stays, placed
*before* the sync, for two reasons.

It names the failure. `uv lock --check` failing tells you the lock is stale
from the step title alone; the same failure inside "Install dependencies
from the lock" reads as an install problem, which is the wrong first
hypothesis.

And it is independent of how the install is spelled. `--locked` is one flag
in one invocation; a future edit that drops or changes it silently removes
the guarantee, and nothing would notice. The 3ms the explicit step costs
buys a check that does not depend on a flag staying put.

## Why the audit changes meaning, and why that is the point

Today `pip-audit` inspects a freshly-resolved environment, i.e. mostly
current releases, while Dependabot raises advisories against `uv.lock`. The
two can disagree indefinitely: an advisory open against a locked version is
invisible to a CI audit that installed something newer.

After this change both read the same set. The audit becomes *more* likely to
fail, because locked versions are by construction older than freshly
resolved ones — and that is correct behavior, not a regression. A pinned
dependency with a known advisory is a real problem; the previous arrangement
hid it behind a resolution nobody shipped.

v5.45 demonstrated the mechanism working when `pip-audit` caught a
vulnerable `uv` pin that review had missed. This change points it at the
versions the project actually pins.

## What the uv venv does *not* contain

`pip install -e .` ran inside the runner's own environment, which ships
`setuptools` — and on the 3.11 image that meant PYSEC-2026-3447, which CI
worked around by upgrading `setuptools` alongside `pip` before installing.

A uv-managed venv has no `setuptools` at all (verified: absent; `pip` is
present only because `pip-audit` depends on it, so it arrives pinned by the
lock and audited like anything else). The workaround and its comment are
removed with the step they belonged to — the advisory cannot apply to a
package that is not installed, and keeping the upgrade would reintroduce an
unpinned package into the audited surface.

## The cost, stated plainly

Pinning CI to the lock removes a property the project had by accident:
a fresh resolution notices when a new upstream release breaks the build,
without waiting for a bump. That is genuinely useful and this change would
lose it.

`test-windows` retains it. It already installed with pip and ran only the
suite; it now does so deliberately, documented as the fresh-resolution
canary. The split is honest about what each job proves — `lint-and-test`
proves the locked set is good, `test-windows` proves current releases have
not broken us — and neither claim was previously being made by anything.
