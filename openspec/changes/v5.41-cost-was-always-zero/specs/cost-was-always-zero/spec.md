## ADDED Requirements

### Requirement: Offline pricing
Halyard SHALL apply the matching local rate and distinguish calculated cost.

#### Scenario: Captured price
- **WHEN** a session already has an explicit provider price
- **THEN** offline estimates do not overwrite that amount.
