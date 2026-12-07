# v5.49 — Recover timer-stop results after a lost Hub response

Status: approved by the user's request to finish the remaining timer fix.

A Hub stop commits its clock-out, clears active state and performs attribution
backfill before responding. A lost response can trigger another transport
attempt or local fallback, reporting that no timer ran. Give each client stop
operation a request identifier and replay its committed result on retry.
