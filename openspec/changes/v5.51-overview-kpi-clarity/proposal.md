# v5.51 — Overview KPI clarity

The Overview tab's "At a glance" strip shows a token total dominated by cache
reads and a cost without its time window. On this machine cache reads accounted
for 96.7% of the volume measured in v5.43, so the headline can overstate the
work a person expects "tokens" to represent. The strip uses the selected
7d/30d/All usage range (30d by default), not the calendar-month report.

Show fresh input plus output as **work tokens** in the strip, and name the
selected range in its heading. Keep the full token breakdown and cost
calculation in Usage Analytics unchanged. This is a dashboard presentation
change; no stored data or collector format changes.
