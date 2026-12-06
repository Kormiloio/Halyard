## Cost basis survives accounting and export

### Read-time pricing

- WHEN the reader prices historical usage against the local table
- THEN the resolved amount is calculated in session JSON, ledger and evidence,
  and the original log line and amendment identity remain intact.

### Stored cost

- WHEN a producer supplies a basis with a stored value
- THEN the reader retains the basis and preserves explicit captured and manual
  zeroes, even if the table would assign a positive cost.
- WHEN a positive stored value has no known basis
- THEN it remains included and its provenance is unknown.
- WHEN local usage has a zero cost or data is missing
- THEN the report distinguishes local from missing, including unpriced models
  and sessions that supply credits alone.

### Project reconciliation

- WHEN a user requests a ledger for a project and period with or without plans
- THEN the text and JSON outputs expose the same cost bases and totals, with
  evidence retaining that breakdown and the markdown digest covering it.
- WHEN the period spans multiple months
- THEN the breakdown combines the monthly bases and preserves the current
  per-month allocation behavior.
