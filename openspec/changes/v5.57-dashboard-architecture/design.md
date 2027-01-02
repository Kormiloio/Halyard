# Dashboard architecture

Separate dashboard HTTP handling, reporting, panel rendering and packaged scripts while keeping the existing offline interface.

Keep halyard.dashboard as the launch module. Move requests to dashboard_http and compose the page in dashboard_ui from a typed reporting snapshot and focused panel modules. Cache only packaged template and script text. Verify deterministic before and after HTML with fixed dates and credentials, and test the installed wheel. No ledger or deployment migration.
