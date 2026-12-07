# Timer-stop recovery

- WHEN a stop commits and its response is lost
  THEN transport fallback or one client retry returns the original stop result.
- WHEN the same identified request is replayed after a new timer starts
  THEN the new timer remains active and the original result is returned.
- WHEN concurrent duplicate stop requests reach the Hub
  THEN one stop and one attribution backfill occur.
- WHEN the Hub rejects a request with a client error
  THEN the client preserves the existing rejection behavior.
- WHEN the Hub remains unavailable
  THEN the existing local fallback remains available.
- WHEN an older client omits the request identifier
  THEN its existing stop payload remains supported.
