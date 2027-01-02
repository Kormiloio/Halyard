# PRD: Halyard Local Activity Dashboard

**Status — May 8, 2026:**
Implemented local surface; maintain and harden. This PRD describes the Glass
Cockpit/local dashboard direction. It remains part of the OSS core, but hosted
or team dashboards are deferred until the local ledger, security posture, and
design-partner demand are stronger. See
[`current-direction.md`](current-direction.md) for the current sequence.

---

## Summary

Halyard should include a local web dashboard, similar in spirit to the
Claude-mem local view, that shows what Halyard is capturing and calculating
while AI-assisted work is happening.

The dashboard is not the source of truth. It is a local read/write interface
over the same plain-text files: `time.timeclock`, `ai-sessions.log`,
`ai-plans.toml`, clients, projects, and invoices.

## Why

The AI Work Ledger is powerful, but raw logs can feel invisible. Users need a
way to see:

- Is Halyard running?
- Is my timer active?
- Did the Claude Code hook capture the session?
- Which project did the AI work get attributed to?
- What models and tools have been used today?
- How much has this client/project consumed so far?
- Which sessions are unattributed or need review?
- What evidence will go into the invoice?

Claude-mem's local dashboard works because it makes background memory activity
legible. Halyard needs the same kind of confidence-building surface for AI work
capture.

## Product Thesis

If Halyard is the ledger, the local dashboard is the instrument panel.

The CLI should remain the fastest workflow, but the dashboard should make the
system understandable at a glance. It should answer "what is going on right
now?" without requiring the user to inspect multiple files.

The design target is a modern "The Bridge": calm, high-density, live, and
operational. It should feel like a professional instrument panel for AI work,
not a generic SaaS admin page.

## Goals

- Show live human and AI work capture in one place.
- Build trust that hooks and collectors are working.
- Surface attribution gaps before invoice time.
- Provide a local-first visual report for current day, project, and month.
- Let users inspect invoice evidence without exposing sensitive prompts or
  code contents.
- Keep all data local unless the user later opts into sync.

## Non-Goals

- Replace the CLI.
- Require a hosted service.
- Become the enterprise dashboard.
- Store a separate database as source of truth.
- Display private prompt or code content by default.

## Primary Views

### The Bridge

The first screen is the operational cockpit. It combines active timer state,
AI capture status, today's spend, model mix, project attribution, and warnings
into one scannable surface.

It should use:

- compact metric tiles for human time, AI sessions, tokens, and cost;
- a live session stream for recent AI work, including surface badges;
- status indicators for hooks, logs, pricing, and attribution health;
- restrained charts for model/tool mix (now surface-aware) and cost over time;
- clear visual labels for captured, calculated, allocated, inferred, and
  missing values;
- a layout that works during real work, not just in a demo.

### Today

Shows the active timer, current project, recent AI sessions, token totals,
model mix, direct AI cost, allocated plan cost, and any capture warnings.

### Projects

Shows each client/project with human hours, AI sessions, AI cost, model mix,
and invoice readiness.

### Sessions

Shows the raw AI session stream from `ai-sessions.log`, with filters for date,
project, tool, model, source, and attribution state. Since v3.5, Claude Code
sessions are badged with their **client surface** (`cli`, `desktop`, or `ide`)
to help developers audit their interface lean.

### Costs

Shows direct API spend, credits, seat allocation, plan configuration status,
and uncertainty labels.

### Invoice Evidence

Shows the client-safe evidence that would be attached to an invoice: tools,
models, sessions, token totals, costs, and trust labels.

### Health

Shows collector and environment status:

- Halyard project detected;
- Claude Code hook installed;
- active timer state;
- latest session captured;
- `ai-sessions.log` writable;
- known pricing table version;
- unattributed session count.

## UX Principles

- Local URL, local data, local trust.
- Read-only by default; writes require explicit confirmation.
- Fast refresh without needing a heavyweight frontend stack at first.
- Designed for confidence and inspection, not vanity analytics.
- Modern operational UI: crisp typography, restrained color, dense tables,
  compact metrics, and clear live status.
- Avoid marketing-page patterns. No hero splash, decorative gradients, or
  oversized cards in the working interface.
- Use color sparingly and semantically: green for healthy capture, amber for
  inferred or needs-review states, red for broken capture or missing files,
  neutral for normal historical data.
- Prefer familiar controls: tabs for views, filters for sessions, toggles for
  cost layers, and concise icon/status indicators for health.
- Keep text legible and layouts stable on laptop and desktop screens.
- No prompt/code transcript display unless the user opts into a future content
  capture feature.
- Clear status language: captured, calculated, allocated, inferred, missing.

## MVP Scope

The first dashboard should be started with:

```bash
halyard dashboard
```

It should bind to localhost, pick an available port, print the URL, and open a
browser only if the user passes `--open`.

MVP views:

- The Bridge overview;
- Today summary;
- recent AI sessions;
- project cost table;
- unattributed sessions;
- collector health.

MVP data sources:

- `time.timeclock`;
- `ai-sessions.log`;
- `ai-plans.toml` when present;
- `halyard.toml`;
- `clients.toml`;
- `projects.toml`;
- selected files under `~/.halyard/` for state only.

## Security & auth (v5.19)

The dashboard binds `127.0.0.1` only and is not a remote service. Its auth
model was hardened in v5.19 (see `docs/trust-model.md` for the full picture):
the token is **no longer handed to an unauthenticated `GET` via `Set-Cookie`**
— it is delivered through the launch URL, and the cookie is set only once a
valid token is presented (B3). Live-update events come from the hub's
authenticated `/v1/events` SSE channel, which the dashboard reaches with a
`?token=` query param because `EventSource` cannot set headers. Every
state-changing request requires `Content-Type: application/json` and rejects
cross-site `Sec-Fetch-Site` (browser-CSRF / DNS-rebinding defence).

## Later Scope

- Live updates through server-sent events or WebSockets. *(Shipped v4.3;
  authenticated v5.19.)*
- Attribution correction workflow.
- Invoice preview and appendix generation.
- Exportable charts.
- Team sync mode after design-partner validation.
- Hosted dashboard backed by the same local file protocol, after security and
  enterprise-readiness work.

## Success Metrics

- A user can run `halyard dashboard` and understand today's human plus AI work
  within 10 seconds.
- A user can tell at a glance whether capture is healthy, degraded, or broken.
- The dashboard clearly shows whether capture is healthy.
- Unattributed sessions are visible before invoice generation.
- The dashboard uses the same report calculations as the CLI.
- The dashboard never becomes required for the core local CLI workflow.

## Stats parity surface (v2.64) — shipped

The commodity "price of admission": the Usage panel matches the stat
screen a developer already sees in their single tool, so Halyard never
looks like *less*. Built almost entirely on existing `UsageAnalytics`
(audit found the data already there) — only one new aggregate.

- **Headline cards**: sessions, **messages** (new aggregate —
  `total_messages` with `message_data_missing_sessions`, mirroring the
  token-missing trust pattern; absent counts are not faked as 0),
  total tokens, active days, current streak, longest streak, peak
  hour, favorite model. Cost stays a card, labelled `· moat`.
- **Contribution heatmap**: range-aware (respects 7d/30d/all), 5
  intensity buckets, legend.
- **Models series**: real per-day per-model stacked chart from
  `DailyUsageBucket.model_io` (the prior chart used a window-wide
  proportional approximation; v2.64 retains the true per-day-per-model
  input/output split, multi-model aware), legend shows per-model
  in/out + % share.
- **Flavour line**: one optional, clearly non-authoritative comparison
  ("not billable"), dashboard-only — never on report or invoice (the
  trust-bearing surfaces).
- **TUI parity**: the `UsagePane` carries the same headline figures
  incl. messages (owner-approved carve-out from the TUI-deferral
  policy for the strategic first-impression surface).
- **Moat-protection invariant**: the parity surface is additive; cost
  + project attribution panels remain present (executable regression
  guard).

## Moat surface (v2.66) — ranks above commodity parity

The dashboard's commodity stats (tokens, streaks, models — the v2.64
parity floor) match what any single-tool dashboard shows. The **moat
surface** shows what none of them can, because none have a project,
client, dollar, attribution provenance, or outcome:

- **Billable evidence per client project** — human time + AI cost +
  outcome split (shipped/in-flight/abandoned via `pr_state`) +
  attribution confidence chip.
- **Cost by client** — spend, not tokens, per client project.
- **Leakage funnel** — adrift $ per remote, each with its exact
  `halyard link-repo` fix (proposed, never run).

These panels render **above** the commodity Usage panel by default and
that ordering is enforced by an executable test: parity is the price
of admission; the moat is the reason to stay, and is never demoted to
make room for vanity stats.

### TUI information parity (v2.70)

The Textual TUI now mirrors the moat + leverage story at **information
parity** (not pixels): a `MoatPane` (cost-by-client, attribution
-confidence mix, per-project billable evidence, leakage rows with the
exact `link-repo` fix) and a `LeveragePane` (shipped % + merged/open/
closed/no-PR/unsynced buckets). Both reuse the same `moat.py` builders
and the shared `leverage.summarize`, so the TUI and web can never
disagree on the moat math. Terminal-appropriate tables/bars stand in
for the web SVGs; this is a presentation lift only — no new captured
data.

### Sortable tables (v2.73)

The dense web tables (recent sessions, sessions adrift, models,
tools, ledger, billable evidence, timeclock, leakage) support
click-to-sort columns — numeric / time / severity / text, blanks
last, asc → desc → clear. The choice persists in `sessionStorage`
and is re-applied across the 10 s auto-refresh (a naive sort would
reset every 10 s). Progressive enhancement: with JS off, the server's
fixed sort is unchanged. Health sorts by severity rank, never the
glyph; columns whose order can't be made unambiguous (free-text
Note, the proposed-fix command) are intentionally not sortable, and
the card-based Budget panel is excluded rather than given a broken
sorter — consistent with "a wrong sort is worse than no sort".

## Credential handling (v5.53)

Only interactive startup may print the authenticated launch URL. Redirected
output must identify the port and explain how to obtain a URL explicitly.
Concurrent dashboard, Hub and CLI startup must use a single private token.

## v5.57 — Dashboard maintenance

The refactor preserves the local CLI, embedded Hub, authenticated service
access, aggregate and single-project views, panel IDs and saved layouts.
Users can still switch usage windows independently of the Wake calendar.
The initial view remains usable without JavaScript. Installed wheels
must contain all scripts, CSS and templates for offline use. Refreshes
must use current credentials without persisting them in packaged files.
