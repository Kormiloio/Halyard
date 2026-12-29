## ADDED Requirements

### Requirement: Dependency audit
Halyard SHALL include dependencies from all supported extras.

#### Scenario: Optional dependency
- **WHEN** an advisory affects an extra that is absent from the base install
- **THEN** the audit includes that extra.
