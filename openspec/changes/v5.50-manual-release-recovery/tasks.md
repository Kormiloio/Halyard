# Tasks

- [x] Add manual tag input and tag-aware checkout/version validation.
- [x] Validate workflow syntax and dispatch the approved v0.2.14 release.
- [ ] Verify release gates and PyPI publication.

YAML syntax and the tag/version guard were checked locally. v0.2.14 passes;
v0.2.13 and main are rejected. The workflow change is on main, while the
release tag continues to identify the validated package tree.

Publication is externally blocked as of December 7, 2026. The original
push-triggered run 47900570995 and manual run 47900619388 both report queued
with zero jobs. Attempts to cancel the duplicate manual run through both cancel
and force-cancel return HTTP 409 saying the run has not been queued yet.
PyPI's v0.2.14 metadata endpoint returns 404. No publication was observed.
