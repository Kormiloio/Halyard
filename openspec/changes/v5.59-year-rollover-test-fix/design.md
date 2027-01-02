# Year rollover test fix

Derive the report fixture's previous month by subtracting one day from the first day of the current month, so the year follows the month. Assert that `db sync --status` prints an ISO date and time after "Last sync:" instead of matching a particular year. No source files change.
