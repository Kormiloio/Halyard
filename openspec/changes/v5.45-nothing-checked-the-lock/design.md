# v5.45 — Design

## Why a pinned `uv` in `dev` rather than `astral-sh/setup-uv`

The action is the conventional route and it is Astral's own, so this is not
a trust judgment about that specific action. It is about what the workflow
already says of itself: the header records that every `uses:` is pinned to
an immutable SHA because a moving tag "lets the upstream owner change what
runs in our CI". A project that cautious about its three existing actions
should not acquire a fourth to run a file comparison.

`uv==0.12.3` in the `dev` extra needs no new mechanism. The existing
`pip install -e ".[dev,all]"` installs it, the pin is exact the way `ruff`'s
is, it lands in `uv.lock` like everything else, and Dependabot can see and
bump it — at which point the gate checks its own bump, which is the correct
behavior rather than a curiosity.

The mild circularity — uv pinned inside the lock that uv verifies — is real
but inert. `uv lock --check` compares `pyproject.toml` against `uv.lock` as
data; it does not consult the installed uv's own version while doing so.

## Why exact, not `>=`

A floating `uv` would make the gate's verdict depend on when CI ran. Lock
format handling changes across uv releases, so a range admits a future uv
that reads `uv.lock` differently from the uv a developer has locally, and
the gate would then report drift that is not there — or miss drift that is.
A gate whose failures are not reproducible gets switched off. The exact pin
makes a disagreement between CI and a developer a version difference they
can see, not a mystery.

## Placement: before the tests, not after

The step goes immediately after `Install dependencies`, ahead of ruff, mypy
and pytest. Drift is a property of two files and is knowable in
milliseconds (`Resolved 97 packages in 3ms` locally); there is no reason to
spend a full matrix run of 2010 tests before reporting it. On a Dependabot
PR — the case this exists for — the failure should be the first thing in
the log.

It runs three times, once per Python in the matrix, which is redundant. A
dedicated job would avoid that at the cost of a second checkout and Python
setup — strictly more wall-clock and more YAML to save milliseconds. The
redundancy is cheaper than the fix for it.

## What this does not defend

The gate proves `uv.lock` is *consistent with* `pyproject.toml`. It does not
prove CI tested what the lock describes, because CI still installs through
pip and resolves fresh from the pyproject constraints. Those remain two
surfaces; this closes the drift between them without merging them.

So a Dependabot PR that widens a bound still gets tested at whatever pip
resolves on the day, not at the pinned set in the lock. That gap is the
subject of the out-of-scope item on `uv sync`, and it is worth stating
plainly here so the gate is not mistaken for more coverage than it gives.
