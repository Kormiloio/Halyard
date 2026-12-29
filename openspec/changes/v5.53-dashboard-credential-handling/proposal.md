# v5.53 — Dashboard credential handling

Background services capture standard output. Concurrent initializers could also observe a partially written secret.

Keep dashboard tokens out of redirected startup output and publish credentials atomically under a shared lock.
