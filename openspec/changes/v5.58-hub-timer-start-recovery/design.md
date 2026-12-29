# Hub timer start recovery

Reconcile delayed Hub starts and local fallback by request ID under the active timer lock.

Generate one random ID for a logical start and reuse it across transports and fallback. Keep the random timer generation independent for v5.52 stop protection. Store the optional start ID in the verified active file. Check the ID, slug and resolved timeclock under the global active lock. Consult Hub state outside file locks only for legacy reconciliation. Reject malformed identifiers before mutation. Use a bounded, process-local set of recent successful start receipts under the existing Hub timer lock. Receipt eviction or Hub restart ends replay protection for completed timers. Preserve explicit refusals and the existing network timeout.
