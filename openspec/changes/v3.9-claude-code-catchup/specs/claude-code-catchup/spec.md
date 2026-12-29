## ADDED Requirements

### Requirement: Claude catch-up
Halyard SHALL use the last recorded session end as the catch-up watermark.

#### Scenario: Missed stop
- **WHEN** the last captured event ends before a later hook starts
- **THEN** the intervening transcript events remain eligible for capture.
