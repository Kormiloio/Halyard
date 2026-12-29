## ADDED Requirements

### Requirement: Late Hub commit
Halyard SHALL return the original timer and write one clock-in.

#### Scenario: Late Hub commit
- **WHEN** the state probe misses the start but the Hub publishes the active file before fallback locks it
- **THEN** Halyard must return the original timer and write one clock-in.

### Requirement: Fallback wins
Halyard SHALL adopt the matching timer into Hub state without a second clock-in.

#### Scenario: Fallback wins
- **WHEN** the original request reaches the Hub after local fallback starts the timer
- **THEN** Halyard must adopt the matching timer into Hub state without a second clock-in.

### Requirement: Independent starts
Halyard SHALL preserve the active timer and report a conflict.

#### Scenario: Independent starts
- **WHEN** a different request uses the same slug or another project directory
- **THEN** Halyard must preserve the active timer and report a conflict.

### Requirement: Repeated delivery
Halyard SHALL return the original response without duplicate events or restarting a stopped timer.

#### Scenario: Repeated delivery
- **WHEN** the same identified start reaches the Hub more than once while its receipt is retained
- **THEN** Halyard must return the original response without duplicate events or restarting a stopped timer.

### Requirement: Compatibility
Halyard SHALL preserve legacy start behavior and leave the timeclock syntax unchanged.

#### Scenario: Compatibility
- **WHEN** a legacy caller omits the start ID
- **THEN** Halyard must preserve legacy start behavior and leave the timeclock syntax unchanged.

### Requirement: Input validation and retention
The Hub SHALL validate start IDs before writing and retain at most 256 successful start receipts.

#### Scenario: Malformed ID
- **WHEN** a start supplies an ID other than 32 lowercase hexadecimal characters
- **THEN** the Hub returns 400 without changing the timer or the timeclock.

#### Scenario: Receipt eviction
- **WHEN** a successful start exceeds the receipt limit
- **THEN** the oldest receipt is evicted and subsequent new timers still receive independent stop identities.
