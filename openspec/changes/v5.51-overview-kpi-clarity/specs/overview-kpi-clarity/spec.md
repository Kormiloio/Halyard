## ADDED Requirements

### Requirement: Work tokens
Halyard SHALL count only fresh input and output as work tokens.

#### Scenario: Work tokens
- **WHEN** cache reads or writes change
- **THEN** Halyard must count only fresh input and output as work tokens.

### Requirement: Selected range
Halyard SHALL label the KPI window with 30d by default or the selected 7d or All range and use that window for all headline values.

#### Scenario: Selected range
- **WHEN** Overview loads or the user selects a range
- **THEN** Halyard must label the KPI window with 30d by default or the selected 7d or All range and use that window for all headline values.

### Requirement: Usage totals
Halyard SHALL retain cache-inclusive usage totals and selected-range API spend.

#### Scenario: Usage totals
- **WHEN** the work-token headline is rendered
- **THEN** Halyard must retain cache-inclusive usage totals and selected-range API spend.

### Requirement: Authenticated recovery
Halyard SHALL replace the stale cookie and provide service URL guidance on authentication or port errors.

#### Scenario: Authenticated recovery
- **WHEN** a valid launch URL arrives with a stale cookie
- **THEN** Halyard must replace the stale cookie and provide service URL guidance on authentication or port errors.
