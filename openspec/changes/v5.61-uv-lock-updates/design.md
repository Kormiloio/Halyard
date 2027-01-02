# Dependabot lockfile updates

Change the Python entry in `.github/dependabot.yml` from `pip` to `uv`, keeping its schedule, limit and the `mcp` major-version ignore rule. Pin `uv==0.13.12` in the dev extra and regenerate `uv.lock` with that version. The existing CI lock check is unchanged. Whether Dependabot updates both files can only be confirmed by its next update PR.
