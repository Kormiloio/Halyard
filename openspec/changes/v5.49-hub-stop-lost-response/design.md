# Design

Generate a UUID per hub_client.stop_timer invocation and retain it across both
transport fallback and one explicit retry after an unavailable response or a
server error. Old request payloads without an identifier retain their behavior.

The Hub serializes timer start/stop mutations with a dedicated lock. For identified
stops it keeps up to 256 recent results in process memory, keyed by validated
project directory and request ID. Store the result before emitting events or
writing HTTP bytes. A replay returns the original result without stopping a
newer timer, writing another clock-out, or repeating attribution backfill.
Validate IDs as 32 lowercase hexadecimal characters before any timer mutation.

Recovery covers immediate retries against the same Hub process while the receipt
is retained. A Hub restart or receipt eviction cannot provide the original result.
Unavailable Hub calls continue to use the existing local fallback. Explicit
client errors retain the existing rejection behavior. No durable format changes.
