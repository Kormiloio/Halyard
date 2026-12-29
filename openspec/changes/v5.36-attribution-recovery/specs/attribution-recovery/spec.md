## ADDED Requirements

### Requirement: Attribution retention
Halyard SHALL inherit attribution only if the group agrees.

#### Scenario: Conflicting rows
- **WHEN** two attributed rows disagree and the selected row lacks a project
- **THEN** the result remains unattributed.
