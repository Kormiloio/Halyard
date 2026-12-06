# Design

- Add an optional `cost_basis` session token. Record `captured` when a collector
  reads a tool-supplied USD amount, `calculated` when it records an amount from
  the local rates, and `manual` for an explicit `record-session --cost` or a
  demo amount. Keep the existing cost value and billing class independent.
- Read-time repricing carries `calculated` in memory, including when a lookup
  with reported usage rounds to zero. An explicit zero supplied by a tool or
  user remains zero. A legacy positive value without a supported basis has
  `unknown` provenance. Use `local` for zero-cost local inference and `missing`
  when no amount can be determined. A credit count alone supplies no USD basis.
- Group costs and counts by basis in the monthly ledger. A matched plan
  supplies `allocated` or `unallocated` where it already supplies or overrides
  the cost today. Fold monthly breakdowns for all-time reporting. A project's
  `mixed` label accompanies the breakdown of its constituent values.
- Keep existing totals, allocation rules and opt-in invoice charging semantics.
  The existing `direct_usd` and `total_direct_usd` fields remain non-plan
  subtotals for compatibility. Human-facing accounting labels and evidence use
  the actual bases, and label pricing-table values as estimates.
- Reuse the report's filtered session set, the ledger builders and the current
  evidence/appendix renderer. Include per-session basis in the current JSON
  session export, and preserve it in the branch activity cache and MCP query.
- Reconcile against metadata from a real Halyard log on a read-only basis. A
  user can use the same report to compare a selected project and month with the
  tool's usage or billing statement. Provider statements remain a separate
  input the user brings to the comparison.
