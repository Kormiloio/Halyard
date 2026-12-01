# v5.45 — Nothing compared the lockfile to the project it locks

## Why

`pyproject.toml` and `uv.lock` are two independent surfaces describing the
same dependencies, and no gate compared them. CI installs with
`pip install -e ".[dev,all]"` and never reads `uv.lock` at all — so a lock
contradicting pyproject passes every check the project has.

That is not hypothetical. Every Python bump Dependabot opened in the
December 1 batch edited `pyproject.toml` and nothing else:

```
f12766b  update anthropic requirement (#52)   pyproject.toml
9c4956b  update textual requirement  (#50)    pyproject.toml
8e3e9cc  update rich requirement     (#49)    pyproject.toml
```

All three merged green with the lock left behind. v5.44+ change
`Align the lock with the bounds #49, #50 and #52 widened` (#63) existed
solely to clean that up, and it was written because someone happened to
look — not because anything failed.

The next one arrived an hour later. #65 (`ruff 0.16.6 → 0.17.6`) bumped the
exact pin in pyproject while `uv.lock` went on pinning `==0.16.6`. It would
have merged in that state had the bump not also tripped a lint rule and
forced a read of the diff.

## The local surface hides it rather than showing it

The obvious objection is that a developer would notice. They would not.
`CLAUDE.md` tells them to work through `uv run`, and `uv run` re-locks
silently. Measured on the drifted tree:

```
lock md5 before uv run   2ed44c915c5b14881b53531180e91edd
uv run python -c "print('ok')"
      Uninstalled 1 package in 2ms
      Installed 1 package in 1ms
lock md5 after           9500a055be4da6ebdb937d2a5730e1dc
```

uv rewrote `uv.lock` to match pyproject and swapped the installed ruff
underneath, without a prompt. So on a Dependabot branch the drift does not
present as an error — it presents as an unexplained `uv.lock` modification
in `git status` that a developer can easily discard or commit without
knowing which it was. The surface that would catch the problem is the one
that erases the evidence.

## What

One step in `lint-and-test`, placed directly after the install so it fails
in seconds rather than after 2010 tests:

```yaml
- name: Check uv.lock matches pyproject.toml
  run: uv lock --check
```

Verified against the exact failure mode. With pyproject moved to
`ruff==0.17.5` and the lock left at `0.17.6`:

```
error: The lockfile at `uv.lock` needs to be updated, but `--check` was provided.
exit 1
```

`uv==0.13.10` joins the `dev` extra to supply it. That follows how `ruff` is
already handled — an exact pin, carried in the lock, visible to Dependabot
for future bumps — rather than adding `astral-sh/setup-uv`, which would be a
fourth third-party action in a workflow whose header explains that each
`uses:` is SHA-pinned because "@v4 lets the upstream owner change what runs
in our CI". The gate needs a version comparison, not a new trust surface.

## Out of scope

- **Making CI install from the lock.** The honest fix for two surfaces is
  one surface: have CI `uv sync` instead of `pip install -e`. That is a real
  change — it alters what CI resolves for every job, and the current
  pip path is deliberate (`install-test.yml` covers the clean no-extras
  install, and the `[dev,all]` spread exists so `pip-audit` sees the optional
  surface, which v5.30 established after 27 advisories sat unseen). Worth
  doing; not worth bundling into a drift guard.
- **A pytest test parsing both files.** It would reimplement uv's own
  comparison approximately and could disagree with it, for no coverage
  `uv lock --check` does not already give. The authoritative check is the
  one uv ships.
- **Running the check on `test-windows`.** Lock contents are
  platform-independent, matching the existing split that keeps
  lint/format/mypy/audit on ubuntu only.
