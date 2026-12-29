## ADDED Requirements

### Requirement: Antigravity capture
Halyard SHALL record session metadata without storing message bodies.

#### Scenario: Unavailable usage
- **WHEN** a conversation has no token counts
- **THEN** usage is marked unavailable and adds no API spend.
