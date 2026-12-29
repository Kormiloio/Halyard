## ADDED Requirements

### Requirement: Scheduled import
Halyard SHALL import supported local sources without duplicating previously recorded sessions.

#### Scenario: Repeated import
- **WHEN** two scheduled runs see the same Codex session
- **THEN** the second run adds no duplicate ledger row.
