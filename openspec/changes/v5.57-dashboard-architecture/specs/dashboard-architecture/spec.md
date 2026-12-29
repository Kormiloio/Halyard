## ADDED Requirements

### Requirement: Launch compatibility
Halyard SHALL retain the dashboard entry points, port selection and project scope.

#### Scenario: Single project and aggregate
- **WHEN** a caller imports `render_dashboard` from `halyard.dashboard`
- **THEN** supplying a project directory selects that project and omitting it selects the aggregate view.

#### Scenario: Existing service
- **WHEN** a login service launches the dashboard with a nondefault port
- **THEN** the loopback listener uses that port and redirected output omits the credential.

### Requirement: Authenticated requests
Halyard SHALL retain the existing host, origin and token checks before protected work.

#### Scenario: Unauthorized dashboard request
- **WHEN** a GET or HEAD request for the page has a valid Host but no valid credential
- **THEN** the response is 401 with no dashboard markup, secret or authentication cookie.

#### Scenario: Cross-origin write
- **WHEN** a POST carries a foreign Origin and a valid cookie
- **THEN** the handler rejects it before dispatching a timer or voyage action.

### Requirement: Reporting windows
Halyard SHALL keep usage, monthly spend, all-time inventory and Wake data independently scoped.

#### Scenario: Historical Wake with recent usage
- **WHEN** the dashboard shows seven days of usage on May 15 with April selected for Wake
- **THEN** usage covers May 9 through 15, the current report covers May, inventory includes all months and Wake shows April.

### Requirement: Offline assets
Halyard SHALL inline all eight dashboard scripts in their existing execution order.

#### Scenario: Installed wheel
- **WHEN** the dashboard renders outside the source tree from a wheel
- **THEN** the page includes the stylesheet and all scripts without a static route, and table and layout initialization precede refresh.

### Requirement: Refresh authentication
Halyard SHALL cache only the packaged script source and resolve the event URL on each render.

#### Scenario: Rotated credential
- **WHEN** the local credential changes between two page renders
- **THEN** the second event URL contains the new credential and the old credential is absent from the page.
