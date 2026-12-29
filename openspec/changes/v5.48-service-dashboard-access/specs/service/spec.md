## ADDED Requirements

### Requirement: Service dashboard access
The service SHALL preserve project scope and provide authenticated access on the selected port.

#### Scenario: Registered sources
- **WHEN** installation runs outside a project with registered session sources
- **THEN** the service starts the aggregate dashboard without --project-dir.

#### Scenario: Explicit project
- **WHEN** --project-dir names a Halyard project
- **THEN** the generated service command retains that explicit scope.

#### Scenario: Invalid scope
- **WHEN** no aggregate sources exist or an explicit project is invalid
- **THEN** installation fails with actionable guidance before writing a service.

#### Scenario: Successful installation
- **WHEN** service installation succeeds
- **THEN** the printed dashboard URL includes the existing local token.

#### Scenario: Installed port
- **WHEN** service url runs
- **THEN** it prints only an authenticated URL using the installed service port.

#### Scenario: Port override
- **WHEN** service url --port specifies a port
- **THEN** the printed URL uses that port, including for foreground dashboards.

#### Scenario: Remote tunnel
- **WHEN** remote instructions are followed with a busy default port
- **THEN** both dashboard and tunnel use the same alternate port and the full URL.
