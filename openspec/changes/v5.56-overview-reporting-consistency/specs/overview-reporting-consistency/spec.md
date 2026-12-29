## ADDED Requirements

### Requirement: Consistent window
Halyard SHALL use the same selected sessions for headline metrics, projects and deduplicated PR outcomes and show all days in the trend.

#### Scenario: Consistent window
- **WHEN** a user changes the Overview window
- **THEN** Halyard must use the same selected sessions for headline metrics, projects and deduplicated PR outcomes and show all days in the trend.

### Requirement: API costs
Halyard SHALL count only API spend in project costs using the shared spending convention.

#### Scenario: API costs
- **WHEN** subscription and API sessions share a project
- **THEN** Halyard must count only API spend in project costs using the shared spending convention.

### Requirement: Full distributions
Halyard SHALL retain the six leading values and combine the rest into an Other segment for each metric.

#### Scenario: Full distributions
- **WHEN** more than six models contribute to spend or token volume
- **THEN** Halyard must retain the six leading values and combine the rest into an Other segment for each metric.

### Requirement: Read-only rendering with private credentials
Halyard SHALL reuse an existing valid private dashboard token without opening its initialization lock.

#### Scenario: Overview rendered with read-only state
- **WHEN** a valid private token exists and the state directory cannot be written
- **THEN** the dashboard can still build the authenticated event stream URL.
