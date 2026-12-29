## ADDED Requirements

### Requirement: PR outcomes
Halyard SHALL include all PR states in the lookup and avoid stale open-only results.

#### Scenario: Merged branch
- **WHEN** the only associated pull request was merged
- **THEN** the result records a merged outcome.
