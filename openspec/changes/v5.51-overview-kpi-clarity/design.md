# v5.51 — Design

`_overview_panels` already receives `UsageAnalytics` for the selected range.
Use `summary.total_input_tokens + summary.total_output_tokens` for the KPI
number and label it `work tokens`. Keep `summary.total_tokens` and the
per-model charts unchanged: they deliberately include cache volume in Usage
Analytics. Add `usage.range.label` to the panel heading so the existing
7d/30d/All control has visible scope at the point of reading the KPI.

The cost KPI continues to use `summary.total_cost_usd`, which is API spend
for the selected range. Its existing aggregation and trust semantics do not
change. HTML escapes the range label even though the values are internal.

No new module, data format, or dependency is needed.

On GET and HEAD, an explicit launch token takes precedence over a stale
cookie. POST authentication remains unchanged. Port conflicts and 401
responses point to the local service URL command without printing a token.
