## ADDED Requirements

### Requirement: Grok recognition
Halyard SHALL classify it separately from Claude Code.

#### Scenario: Foreign hooks
- **WHEN** a Claude hook receives the documented Grok signature
- **THEN** it writes no Claude session.
