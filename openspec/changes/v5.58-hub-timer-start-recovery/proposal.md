# v5.58 — Hub timer start recovery

Windows CI run 52427413005 failed in test_status_json_reads_active_timer_from_hub. After an unanswered start, the Hub state probe can miss a commit that is visible by the time local fallback takes the active lock. Slug matching alone cannot identify the caller.

Reconcile delayed Hub starts and local fallback by request ID under the active timer lock.
