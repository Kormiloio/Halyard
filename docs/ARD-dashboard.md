# Dashboard module boundaries (v5.57)

## Decision

Keep the public launch and rendering imports in `halyard.dashboard`.
Startup owns the listening socket, browser launch and embedded Hub lifetime.
`dashboard_http` handles HTTP parsing, authentication, response headers
and dispatch to existing actions. The renderer never imports the server.

Within `dashboard_ui`, the data module assembles one report snapshot per
render using the existing ledger, budget, usage and trust APIs. Calendar
spend, selected usage, all-time inventory and the Wake month remain distinct.
The page composes panel HTML and template variables. Panel modules share
escaping, macros and formatters without importing the page or launcher.

Browser code ships as JavaScript files under `templates/dashboard`.
Cache the source text and inline it in the original execution order.
Substitute the JSON-encoded event URL only after reading the cached source.
This preserves single-response loading and avoids new unauthenticated routes.
The existing Jinja page and CSS remain the source of the document structure
and styles. A fresh interpreter picks up changes to packaged assets.

## Verification

Exercise existing HTTP, privacy and rendering tests, compare deterministic
pages across the refactor, and render from an installed wheel in CI. Changes
to layout, authentication policy, ledger format and reporting formulas
are outside this refactor.
