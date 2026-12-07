# v5.50 — Manual release workflow recovery

The approved v0.2.14 tag exists, but GitHub created no publishing run. Actions
and the publish workflow are enabled. Add a manual dispatch for an existing
version tag so release recovery uses the same checks and trusted publishing.
This implements recovery within the user's approved publication request.
