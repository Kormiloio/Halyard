## ADDED Requirements

### Requirement: Release recovery
The release workflow SHALL apply the release gates to both manual version tags and pushed tags.

#### Scenario: Manual dispatch
- **WHEN** an existing version tag is manually dispatched
- **THEN** checkout that tag and run the existing release gates before publication.

#### Scenario: Tag push
- **WHEN** a tag is pushed normally
- **THEN** retain the existing tagged release behavior.

#### Scenario: Invalid release
- **WHEN** the supplied tag format or package version is invalid
- **THEN** fail before building or publishing.
