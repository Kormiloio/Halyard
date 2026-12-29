## ADDED Requirements

### Requirement: Lock agreement
Halyard SHALL fail the lock check before running CI tests.

#### Scenario: Changed pin
- **WHEN** a developer changes a pinned dependency alone
- **THEN** the lock check fails before testing.
