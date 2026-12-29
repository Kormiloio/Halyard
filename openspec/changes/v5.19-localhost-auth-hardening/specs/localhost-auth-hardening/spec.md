## ADDED Requirements

### Requirement: Local authentication
Halyard SHALL deny protected operations and keep per-user credentials private.

#### Scenario: Unauthenticated page
- **WHEN** a request presents no credential
- **THEN** the dashboard returns 401 without setting an authenticated cookie.
