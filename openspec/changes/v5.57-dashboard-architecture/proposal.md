# v5.57 — Dashboard architecture

The dashboard mixes HTTP access control, report selection, panel formatting and eight scripts in one module. Separating them makes it easier to test each change against the contracts introduced in v5.51 through v5.56.

Separate dashboard HTTP handling, reporting, panel rendering and packaged scripts while keeping the existing offline interface.
