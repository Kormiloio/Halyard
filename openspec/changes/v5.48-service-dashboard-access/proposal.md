# v5.48 — Background dashboard setup and access

Status: approved through the user's request to implement the recommended setup
and dashboard-access improvements on December 7, 2026.

Service installation fails from home even when the dashboard finds registered
projects. Service output also omits the authentication query, and remote users
encounter port collisions while creating SSH tunnels.

Use the dashboard's aggregate source discovery for default service installation,
retain explicit project scope, print an authenticated launch URL, add a command
to retrieve that URL later, and document remote access and service lifecycle.
