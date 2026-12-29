## ADDED Requirements

### Requirement: Invalid tag
Halyard SHALL reject the release before installing repository code.

#### Scenario: Invalid tag
- **WHEN** manual input is malformed or the tag disagrees with pyproject.toml
- **THEN** Halyard must reject the release before installing repository code.

### Requirement: Unprivileged build
Halyard SHALL grant only repository read access and withhold the publishing environment.

#### Scenario: Unprivileged build
- **WHEN** validation, installation, tests and builds run
- **THEN** Halyard must grant only repository read access and withhold the publishing environment.

### Requirement: Artifact handoff
Halyard SHALL publish only the checked distributions from the same workflow run without checking out the repository again.

#### Scenario: Artifact handoff
- **WHEN** every build gate succeeds
- **THEN** Halyard must publish only the checked distributions from the same workflow run without checking out the repository again.
