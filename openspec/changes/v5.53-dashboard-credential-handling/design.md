# Dashboard credential handling

Keep dashboard tokens out of redirected startup output and publish credentials atomically under a shared lock.

Use the existing per-path process and thread lock in the private state directory. Recheck ownership and validity inside the lock. Replace via a private temporary file in the same directory. Detect redirected stdout so previously installed services also benefit without rewriting their configuration.
