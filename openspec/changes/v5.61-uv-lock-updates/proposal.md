# v5.61 — Dependabot lockfile updates

Dependabot's uv bump (PR 70) changed `pyproject.toml` without `uv.lock`, so `uv lock --check` failed in CI.

Configure Dependabot with the `uv` ecosystem so that Python updates carry the lockfile, and apply the pending uv 0.13.12 bump with a regenerated lock. v5.60 is reserved for the outcome-graph pilot follow-up.
