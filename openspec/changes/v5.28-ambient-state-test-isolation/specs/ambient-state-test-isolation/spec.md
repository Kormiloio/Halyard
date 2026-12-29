## ADDED Requirements

### Requirement: Ambient isolation
Halyard SHALL isolate ambient state and construct valid dates across month boundaries.

#### Scenario: First of month
- **WHEN** fixture data needs the day before March 1
- **THEN** the fixture uses a valid February date.
