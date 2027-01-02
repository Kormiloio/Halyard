# v5.59 — Year rollover test fix

Two tests began failing on 2027-01-01. One built "last month" as December of the current year, which is in the future during January. The other expected the literal year 2026 in the last-sync time.

Make both tests independent of the calendar year. Product behavior does not change.
