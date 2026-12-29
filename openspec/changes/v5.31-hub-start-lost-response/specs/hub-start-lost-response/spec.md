## ADDED Requirements

### Requirement: Start reconciliation
Halyard SHALL adopt the matching active timer without duplicating the clock-in.

#### Scenario: Lost acknowledgement
- **WHEN** the matching active file exists after a timeout
- **THEN** the caller reports success with one clock-in.
