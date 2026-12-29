## ADDED Requirements

### Requirement: Locked CI
Halyard SHALL bootstrap the pinned uv version and use the locked extras.

#### Scenario: Clean runner
- **WHEN** CI creates an environment on an empty runner
- **THEN** it installs the locked versions without updating the lockfile.
