# v5.54 — Release privilege isolation

Package installation and tests currently run with the same publishing authority as the final upload.

Validate release tags before installation and reserve PyPI identity permissions for a separate publishing job.
