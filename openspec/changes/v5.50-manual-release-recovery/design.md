# Design

Add workflow_dispatch with a required tag string. Checkout refs/tags/<input>
for manual dispatch and github.ref for ordinary pushes. Pass the selected tag
through a job environment variable, validate its vX.Y.Z form, and compare it to
pyproject.toml from the checked-out tree. Keep all test, audit, build and clean
wheel checks before the existing trusted-publisher step. The manual workflow
runs from main while checking the exact existing release tag. No tag moves.
