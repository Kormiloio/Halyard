## ADDED Requirements

### Requirement: Large Codex sessions
Halyard SHALL stream the session with a per-line bound.

#### Scenario: Bounded stream
- **WHEN** a 30 MB rollout contains ordinary small records
- **THEN** token counts near the end remain readable.
