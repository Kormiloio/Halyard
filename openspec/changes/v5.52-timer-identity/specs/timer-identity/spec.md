## ADDED Requirements

### Requirement: Same second restart
Halyard SHALL leave the replacement active and skip duplicate backfill.

#### Scenario: Same second restart
- **WHEN** a replacement timer starts with the same slug and timestamp before fallback
- **THEN** Halyard must leave the replacement active and skip duplicate backfill.

### Requirement: Delayed delivery
Halyard SHALL preserve the new timer in the Hub and on disk.

#### Scenario: Delayed delivery
- **WHEN** a delayed identified stop arrives after a different timer starts
- **THEN** Halyard must preserve the new timer in the Hub and on disk.

### Requirement: Compatibility
Halyard SHALL allow local stop and preserve existing timeclock syntax.

#### Scenario: Compatibility
- **WHEN** the Hub is unavailable with an unchanged legacy timer
- **THEN** Halyard must allow local stop and preserve existing timeclock syntax.

### Requirement: Windows timer writes
Halyard SHALL release the same byte range it locked after a clock-out flush.

#### Scenario: Append moves the file position
- **WHEN** a Windows stop appends and flushes an existing timeclock
- **THEN** the stop succeeds and the next writer can lock the timeclock.
