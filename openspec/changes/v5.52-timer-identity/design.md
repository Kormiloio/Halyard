# Timer identity

Bind Hub retries and local fallback to the original timer and serialize cross-project changes to the active file.

Store a random generation in new active files. Legacy files use a stable fingerprint of their verified fields. Read the target before network I/O. Recheck it under a global active-file lock before mutation, always taking the timeclock lock second. Never hold the file lock across HTTP calls. A missing response cannot prove success. Keep the bounded Hub receipt cache and accept older requests without a generation.

Windows byte-range locks start at the descriptor position. Anchor both
operations at byte zero, restore the writer position on acquisition and
flush buffered writes before releasing the range.
