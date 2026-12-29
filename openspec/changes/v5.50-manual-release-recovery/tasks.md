# Tasks

- [x] Add manual tag input and tag-aware checkout/version validation.
- [x] Validate workflow syntax and dispatch the approved v0.2.14 release.
- [x] Verify release gates and PyPI publication.

YAML syntax and the tag/version guard were checked locally. v0.2.14 passes;
v0.2.13 and main are rejected. The workflow change is on main, while the
release tag continues to identify the validated package tree.

Publication was externally blocked on December 7, 2026. The original
push-triggered run 47900570995 and manual run 47900619388 both report queued
with zero jobs. Attempts to cancel the duplicate manual run through both cancel
and force-cancel return HTTP 409 saying the run has not been queued yet.
PyPI's v0.2.14 metadata endpoint returned 404 then.

On December 10, 2026 (ET), manual run 48700357427 started normally and passed
the tag/version check, lint, formatting, mypy, pytest, build, dependency audit,
artifact check, clean-wheel install, and trusted PyPI publishing steps. PyPI's
v0.2.14 metadata endpoint lists both the wheel and source distribution.
