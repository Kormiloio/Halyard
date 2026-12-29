# Release privilege isolation

Validate release tags before installation and reserve PyPI identity permissions for a separate publishing job.

Use a fresh runner and the existing pypi environment for the final job. Pass distributions through a named immutable workflow artifact. Require a matching version tag on both push and manual runs. Never execute scripts from the artifact in the publishing job.
