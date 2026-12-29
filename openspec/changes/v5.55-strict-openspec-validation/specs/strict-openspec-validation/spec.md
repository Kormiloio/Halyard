## ADDED Requirements

### Requirement: Complete inventory
Halyard SHALL check every active change without touching archived history.

#### Scenario: Complete inventory
- **WHEN** a contributor runs strict validation
- **THEN** Halyard must check every active change without touching archived history.

### Requirement: CI gate
Halyard SHALL fail the specification job independently of the Python test matrix.

#### Scenario: CI gate
- **WHEN** a required capability delta is absent or malformed
- **THEN** Halyard must fail the specification job independently of the Python test matrix.
