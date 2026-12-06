# Halyard Integration Contract

**Status — 2026-05-17:** Stable surface, additively versioned. This
document declares what external tools, downstream consumers, and the
additive Halyard-Enterprise layer may rely on.

## Why this exists

Halyard's durable value is a plain-text, locally-owned record of AI
work. For that to be a foundation others can build on (CI gates,
dashboards, finance/ROI tooling, the Halyard-Enterprise layer), the
*format* must be a contract, not an implementation detail. This is
that contract.

## The two surfaces you may build on

### 1. `ai-sessions.log` line grammar

Append-focused, UTF-8, one record per line. Two record types:

- **`s ` session record** — positional head
  (`s <start> <end> <tool> <model> <input_tok> <output_tok> <cost_usd>`)
  followed by space-delimited `key=value` tokens. Free-text values
  are percent-encoded so they cannot forge delimiters.
- **`a ` amendment record** — `a <session_hash> key=value …`, a
  correction keyed to the hash of an earlier `s ` line. The log is
  append-focused; corrections layer, they do not mutate.

Guarantees:

- **Additive only.** New optional `key=value` tokens may be
  introduced; the positional head and existing key semantics do not
  change meaning under you.
- **Old lines always parse.** A line written by an older Halyard is
  forever readable by a newer one.
- **Cost basis.** `cost_basis=captured|calculated|manual` is optional.
  It describes the amount on the session line independently of `billing`.
  It denotes an amount supplied by the tool, calculated from local rates,
  or entered by a user, respectively. An explicit recorded zero with a
  basis is preserved. Older lines without a basis still parse.
- **Unknown tokens are preserved, not dropped** (shipped, v2.75).
  This is the **documented extension point**: a consumer (including
  Halyard-Enterprise) may add its own well-formed `key=value` tokens
  (e.g. `cost_center=`, `org_unit=`, `roi_ref=`) and Halyard
  round-trips them verbatim, percent-encoded on re-emit, **without
  interpreting them**. Reserved/known keys always win and cannot be
  shadowed by an extension token.

### 2. `--json` output schema (v2.69)

`report`, `usage`, `budget`, `status`, `evidence`, `health`,
`doctor` emit machine-readable JSON via the shared `jsonio` seam:
ISO datetimes, `Path`→str, `Decimal`→number, `_`-prefixed fields
omitted, errors as `{"error": …}` with non-zero exit. **Keys are
additive-only**; a documented key does not change type or meaning
under you. This is the contract for CI, scripts, and programmatic
consumers.

`report --json --json-sessions` exposes each session's resolved `cost_basis`,
including `local`, `missing`, and `unknown`. `report --ledger --json` adds
`ledger.cost_by_basis` to the summary and `cost_by_basis` to each project row.
`evidence --json` exposes the summary as `cost.by_basis`. These maps are keyed
by basis and contain `{sessions, usd}` objects. `allocated` and `unallocated`
apply to report-time plan attribution. `missing` and `unallocated` contribute
zero to subtotals because no dollar amount was available or allocated.
`direct_usd` and `total_direct_usd` remain non-plan subtotals that can contain
several cost bases.

## What is NOT contractual

- The SQLite cache (`~/.halyard`) — a rebuildable read-model, schema
  may change freely; never read it directly, read the log or `--json`.
- Internal Python module layout, function signatures, TUI/dashboard
  HTML.
- Display labels may refine. Cost bases in the JSON maps and the distinction
  between cost basis and inferred project attribution are stable.

## Attribution semantics

The attribution slug is `payer:work-unit` — an opaque
`namespace:unit` label for *whoever bears the cost*. Halyard OSS does
not interpret organizational hierarchy. A client you bill and an
internal cost center you measure ROI on are the same primitive with
different consumers; rollups/chargeback/ROI are an additive
Halyard-Enterprise layer over this contract, not a fork of it.

## Stability promise

Within the `0.x` line: additive changes only to the two surfaces
above; no silent semantic change to an existing token/key; unknown
tokens preserved (per v2.75). A breaking change to either surface
would be called out explicitly in the changelog and gated behind a
major version. Build on the log line and `--json`; treat everything
else as internal.
