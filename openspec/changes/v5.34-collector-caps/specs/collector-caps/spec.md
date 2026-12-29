## ADDED Requirements

### Requirement: Collector limits
Halyard SHALL use bounded reads and reject symlink inputs.

#### Scenario: Symlink source
- **WHEN** an importer receives a symlink to another file
- **THEN** the shared line reader skips it.
