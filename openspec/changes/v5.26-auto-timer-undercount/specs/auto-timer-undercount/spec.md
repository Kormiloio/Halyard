## ADDED Requirements

### Requirement: Time coverage
Halyard SHALL add only uncovered eligible time.

#### Scenario: Partial overlap
- **WHEN** a ten-minute session already has five minutes covered
- **THEN** only the five uncovered minutes are eligible.
