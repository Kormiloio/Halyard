## ADDED Requirements

### Requirement: Database isolation
Halyard SHALL use temporary storage and guard the real cache.

#### Scenario: Real cache present
- **WHEN** the developer already has a populated cache
- **THEN** test writes leave the original database unchanged.
