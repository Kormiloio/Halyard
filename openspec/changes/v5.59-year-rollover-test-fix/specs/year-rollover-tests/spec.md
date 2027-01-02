## ADDED Requirements

### Requirement: Calendar-independent date tests
Tests of reporting and sync status SHALL pass regardless of the current year, including in January.

#### Scenario: Run in January
- **WHEN** the suite runs in January
- **THEN** the previous-month fixture is dated December of the previous year
