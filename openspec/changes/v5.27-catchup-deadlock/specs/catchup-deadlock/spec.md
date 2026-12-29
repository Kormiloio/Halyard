## ADDED Requirements

### Requirement: Bounded catch-up
Halyard SHALL limit the catch-up interval so later capture can resume.

#### Scenario: Old watermark
- **WHEN** a dormant session resumes beyond the maximum catch-up reach
- **THEN** the anchor advances to the start of the allowed interval.
