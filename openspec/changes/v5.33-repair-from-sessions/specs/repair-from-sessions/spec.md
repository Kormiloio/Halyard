## ADDED Requirements

### Requirement: Historical recovery
Halyard SHALL show missing eligible intervals without duplicating existing time.

#### Scenario: Repeated repair
- **WHEN** the same evidence is processed after repair
- **THEN** no additional interval is proposed.
