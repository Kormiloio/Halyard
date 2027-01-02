## ADDED Requirements

### Requirement: Lockfile-aware dependency updates
Automated Python dependency updates SHALL be configured to keep `uv.lock` consistent with `pyproject.toml`.

#### Scenario: Dependency bump
- **WHEN** Dependabot proposes a Python dependency update
- **THEN** it uses the uv ecosystem and the CI lock check validates the result
