## ADDED Requirements

### Requirement: Timeclock continuity
Halyard SHALL restore persisted presence and support review of timeclock repairs.

#### Scenario: Restart
- **WHEN** the Hub restarts with a valid presence record
- **THEN** it can resume tracking without discarding earlier activity.
