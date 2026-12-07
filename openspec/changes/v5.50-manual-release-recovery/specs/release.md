# Release recovery

- WHEN an existing version tag is manually dispatched
  THEN checkout that tag and run the existing release gates before publication.
- WHEN a tag is pushed normally
  THEN retain the existing tagged release behavior.
- WHEN the supplied tag format or package version is invalid
  THEN fail before building or publishing.
