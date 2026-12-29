## ADDED Requirements

### Requirement: Service output
Halyard SHALL print only a token-free access hint and keep explicit service URL retrieval available.

#### Scenario: Service output
- **WHEN** the dashboard starts with redirected output
- **THEN** Halyard must print only a token-free access hint and keep explicit service URL retrieval available.

### Requirement: Interactive launch
Halyard SHALL retain authenticated terminal and browser launch URLs.

#### Scenario: Interactive launch
- **WHEN** the user runs the dashboard from a terminal
- **THEN** Halyard must retain authenticated terminal and browser launch URLs.

### Requirement: Concurrent initialization
Halyard SHALL converge on one valid private token without exposing an incomplete file.

#### Scenario: Concurrent initialization
- **WHEN** multiple clients initialize or repair a credential at once
- **THEN** Halyard must converge on one valid private token without exposing an incomplete file.
