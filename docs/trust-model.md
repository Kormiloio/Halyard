# Trust Model

Halyard's cost basis describes where a dollar amount came from. Cost basis
and project attribution answer separate questions.

| Basis | Meaning |
|---|---|
| `captured` | The tool supplied the USD amount. It can differ from the eventual provider bill. |
| `calculated` | Halyard used its local pricing table. For a subscription tool, this can be an API-rate equivalent of the usage. |
| `allocated` | Halyard assigned part of a configured plan to the session. |
| `manual` | The amount was supplied explicitly, such as with `record-session --cost`. |
| `local` | Halyard identified on-device inference with zero provider cost. |
| `unknown` | The ledger contains a dollar amount whose source is unavailable. |
| `missing` | Halyard has no dollar amount for the session. |
| `unallocated` | A matched plan supplied no allocation. |
| `mixed` | The total contains sessions with multiple cost bases. |

Project attribution can be inferred from timeclock overlap. Use
`halyard confirm-attribution` to review it. Confirming a project doesn't
change the dollar basis.

## Reconcile a project

Run these from the Halyard project or hub directory that holds the ledger.

```sh
halyard report --ledger --month 2026-05 --project acme:auth
halyard report --ledger --month 2026-05 --project acme:auth --json --json-sessions
halyard evidence --month 2026-05 --project acme:auth
```

Compare the session count, dates, and token totals with the tool's usage
record. Compare tool-reported dollars with the provider statement. Review
pricing-table estimates against the usage and local model rates. For a
subscription shared across projects, run the ledger for the entire month
without a project or client filter so the allocation includes all projects.
The session array represents amounts before plan allocation and can contain
local paths and notes. Use the evidence export when sharing aggregate data.

## Invoices and evidence

`halyard invoice acme --include-ai-evidence` uses the same basis labels in
its appendix. The standalone `halyard evidence` output includes a keyless
SHA-256 digest of the markdown body. A recipient can recompute the digest
to check that the body matches the expected digest. Authorship requires
separate evidence.

Halyard Enterprise provides signed appendices. A signature can bind the
packet to a signer and ledger snapshot while preserving each cost basis.

## State-file integrity

Halyard keeps small trusted-state files under `~/.halyard/` (the active
timer, the hub pointer). The `state_integrity` setting in `halyard.toml`
(or the `HALYARD_STATE_INTEGRITY` env override) controls verification.
The guarantees are stated honestly here so the security posture is not
overclaimed:

| Mode | Sidecar | What it actually protects against |
|------|---------|-----------------------------------|
| `off` (default) | none | Nothing. No integrity. |
| `hash` | `.sha256` (unkeyed) | Accidental corruption and naive single-file edits **only**. It is **not** tamper-resistant: an attacker who can write the state file can recompute and rewrite the `.sha256` sidecar. Do not rely on it as a security control. |
| `hmac` | `.hmac` keyed with `~/.halyard/integrity.key` (0600) | Tampering by any process that **cannot read the key file**. It is **not** a defense against a full local-account compromise — an attacker who can read `~/.halyard/integrity.key` can forge a valid sidecar. It raises the bar from "anyone who reads this open-source code" to "an attacker who can also read the 0600 key". |

`hmac` fails closed: if the key is missing or unreadable at verification
time, the read raises an integrity error rather than silently accepting
unverified content.

**Recovery.** Switching `off`/`hash` → `hmac` (or deleting
`integrity.key`) leaves existing state files without a valid `.hmac`
sidecar. The next read fails the integrity check; `halyard` degrades
gracefully (the active-timer / hub lookups return "none" rather than
crashing) and the next write through the Halyard CLI regenerates the key
and sidecar.

To **downgrade** a level deliberately (`hmac` → `hash`/`off`, or
`hash` → `off`), use:

    halyard config integrity-migrate <off|hash|hmac>

A plain `write_trusted_state` in a weaker mode is intentionally not
sufficient — the v5.19/B13 sidecar-strength floor leaves any stronger
pre-existing sidecar in place so verification can never silently
downgrade. The `integrity-migrate` CLI is the *explicit*, trusted
operation that removes the now-stale sidecar after writing the new one,
and it confirms before stripping tamper-evidence on a downgrade to
`off`. (Update `state_integrity` in `halyard.toml` first; the CLI also
prints a reminder to do so.)

## Local dashboard

`halyard dashboard` / the background service run a small HTTP server that
is **bound to `127.0.0.1` only** — it is never exposed beyond the
loopback interface. It is not a remote service and must not be put behind
a public reverse proxy.

Protections on that server (hardened in v5.19):

- `Host` is validated against `127.0.0.1`/`localhost` (blocks
  DNS-rebinding).
- **Browser-CSRF defence:** state-changing requests must send
  `Content-Type: application/json` and must not carry a cross-site
  `Sec-Fetch-Site`. A malicious web page can only issue a CORS *simple
  request* (`text/plain`, form-encoded) without a preflight — those are
  rejected; an `application/json` request from another origin triggers a
  preflight the server never answers.
- **Authentication:** every read/write endpoint the dashboard or hub owns
  (`/v1/ingest`, `/v1/state`, `/v1/events`, `/v1/collisions`,
  `/v1/state/timer`, `/v1/state/presence`, and the dashboard POST actions)
  requires a 256-bit token, compared in constant time. The token is sent
  via the `X-Halyard-Token` header, the `halyard_token` cookie, or — for
  the SSE `EventSource`, which cannot set headers — a `?token=` query
  param on a URL only the authenticated page receives. The dashboard
  *page itself* is also auth-gated (`GET /` and `HEAD /` return 401
  without the token); the HTML body embeds ledger contents (costs,
  projects, branches, home-directory paths), so an unauthenticated
  render would defeat the rest of the model. The token is delivered via
  the launch URL, not an unconditional `Set-Cookie`.
- **Token file:** the token lives in a `0600` file under a `0700`
  `~/.halyard/`, created atomically with
  `O_CREAT|O_EXCL|O_WRONLY|O_NOFOLLOW` (no world-readable window,
  symlink-safe, race-free). A pre-existing token is trusted only if it is
  a regular file owned by the current user.
- **Same-host machine-to-machine ingest:** Halyard's own emitters can reach
  the hub over an `AF_UNIX` socket (`~/.halyard/hub.sock`, `0600`)
  authenticated by OS peer-credential (`SO_PEERCRED` on Linux,
  `getpeereid` on macOS) — a same-user process is trusted with no shared
  secret; a different UID is rejected. TCP loopback (browser, external
  OTLP) continues to use the token.
- **OTLP exception:** `/v1/traces` stays unauthenticated on loopback so the
  zero-config VS Code Copilot OTLP exporter (which cannot send a token)
  keeps working. Its impact is bounded by the loopback `Host` check, the
  `application/json`/`Sec-Fetch-Site` CSRF rules, a finalize-on-eviction
  accumulator cap, and a socket read timeout. (A forged-timestamp
  plausibility bound on spans is a tracked follow-up, not yet shipped — a
  same-user process could otherwise inject telemetry with implausible
  timestamps.)
- POST bodies are size-capped; concurrent SSE connections are bounded.

Residual risk: a co-located process running **as your own user** can read
the `0600` token file and authenticate, and can connect to the `AF_UNIX`
socket (same UID). The dashboard defends against *other local users* and
browser-origin CSRF/DNS-rebinding, but it is not a security boundary
against compromise of your own account.

## Files Halyard writes

Halyard creates or appends to these user-owned files. It **preserves
existing keys** (it merges, it does not template over your config) and
**refuses to overwrite a file that exists but does not parse as JSON**
(it errors with an actionable message instead of destroying it):

- `~/.claude/settings.json` and `<project>/.claude/settings.json` —
  Claude Code hook entries.
- `~/.gemini/settings.json` — Gemini CLI hook entries.
- `~/.cursor/hooks.json` — Cursor hook entries.
- `<project>/.vscode/tasks.json` — VS Code manual-capture tasks.
- `<project>/halyard.toml`, `clients.toml`, `projects.toml`,
  `time.timeclock`, `ai-sessions.log`, `ai-plans.toml`,
  `.gitignore` — created by `halyard init` in the project directory.
- `~/.halyard/` — `active`, `hub`, optional integrity sidecars/key,
  the dashboard token, the SQLite read cache.

Halyard never writes outside the user's home, the project directory, or
the system temp dir.
