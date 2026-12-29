## ADDED Requirements

### Requirement: Timer-stop recovery
The Hub SHALL replay retained stop results and preserve compatibility with older clients.

#### Scenario: Lost response
- **WHEN** a stop commits and its response is lost
- **THEN** transport fallback or one client retry returns the original stop result.

#### Scenario: New timer
- **WHEN** the same identified request is replayed after a new timer starts
- **THEN** the new timer remains active and the original result is returned.

#### Scenario: Concurrent duplicate
- **WHEN** concurrent duplicate stop requests reach the Hub
- **THEN** one stop and one attribution backfill occur.

#### Scenario: Client error
- **WHEN** the Hub rejects a request with a client error
- **THEN** the client preserves the existing rejection behavior.

#### Scenario: Offline fallback
- **WHEN** the Hub remains unavailable
- **THEN** local fallback may close only the original timer as specified in v5.52.

#### Scenario: Legacy request
- **WHEN** an older client omits the request identifier
- **THEN** its existing stop payload remains supported.
