# Service dashboard access

## Requirement — discovery parity
- WHEN installation runs outside a project with registered session sources
  THEN the service starts the aggregate dashboard without --project-dir.
- WHEN --project-dir names a Halyard project
  THEN the generated service command retains that explicit scope.
- WHEN no aggregate sources exist or an explicit project is invalid
  THEN installation fails with actionable guidance before writing a service.

## Requirement — authenticated access
- WHEN service installation succeeds
  THEN the printed dashboard URL includes the existing local token.
- WHEN service url runs
  THEN it prints only an authenticated URL using the installed service port.
- WHEN service url --port specifies a port
  THEN the printed URL uses that port, including for foreground dashboards.
- WHEN remote instructions are followed with a busy default port
  THEN both dashboard and tunnel use the same alternate port and the full URL.
