## ADDED Requirements

### Requirement: Stale Hub
Halyard SHALL report the stale pointer and provide recovery guidance.

#### Scenario: Missing directory
- **WHEN** the pointer exists but its target has moved
- **THEN** doctor identifies the configured path and explains recovery.
