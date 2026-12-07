# Design

Allow optional project paths throughout the service providers. A missing path
omits --project-dir from the generated service command, letting the dashboard
resolve registered projects and the hub on every start. Explicit paths retain
existing scoping. Existing service files continue to work until reinstalled.

The CLI validates default aggregate sources using aggregate_session_dirs, just
as dashboard does. Explicit scope requires a valid Halyard project. Provider
install return values stay compatible. CLI output builds the authenticated URL
using the existing secure token loader. service url reads the provider's stored
port, with an explicit port override for foreground dashboards. Tokens are
printed only on install or explicit URL retrieval, and are never embedded in
service definitions. Document matching local and remote ports for Host checks.
