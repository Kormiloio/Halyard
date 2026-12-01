# v5.15 — Assured outcome signal

**Status:** proposed, not ratified · **Drafted:** 2026-11-27

> **Version number is provisional.** Renumber to fit the roadmap. This change
> does not claim priority over the gate recorded in
> `docs/AI-work-intelligence.md`: *"Outcome/work-quality analytics are gated on
> design-partner pull. They should not become the next build priority until
> real users ask for them."* That gate stands. This is a proposal waiting
> behind it, written so the data model does not have to be redesigned when it
> opens.

## Why

`docs/AI-work-intelligence.md` names the reason Halyard has not built outcome
analytics:

> *"Halyard should avoid claiming exact ROI from metadata alone."*

That is the right call. Inferring effectiveness from token counts, churn and
branch patterns is guesswork wearing a number.

**The constraint is "from metadata alone."** It dissolves if an outcome signal
arrives from outside, carrying its own evidence and provenance — not inferred
by Halyard, merely recorded by it.

The outcome graph (v3.0) already links sessions to commits, branches, PR refs
and merge state. Its terminal signal today is *merged*. Merged is a statement
about process, not about whether the work holds up.

## What changes

Halyard accepts an **assured outcome event** from an external producer and
attaches it to the existing outcome graph. Halyard does not compute it, does
not interpret its internals, and does not judge it.

```
session  →  commit  →  branch  →  PR  →  merged  →  [assured outcome]
                                                      ↑
                                            external producer, with provenance
```

This turns cost-per-merge into **cost per assured outcome**, which is the
number Halyard's own documents reach for and decline to claim.

Producers are deliberately generic. Binnacle is the richest, not the only one:

| Producer | Signal |
|---|---|
| CI | Suite passed, at a named revision |
| Coverage tooling | Coverage delta |
| Code review | Approved, by whom |
| Binnacle | Assurance readings, freeboard, evidence state |

## Non-goals

- **Halyard does not compute assurance.** It records what a producer asserts
  and who asserted it.
- **No human-effort tracking.** Not review time, clarification time or
  remediation time. Out of scope permanently, not deferred.
- **No prompt or source capture.** An outcome event carries identifiers,
  scalars and provenance. Never content.
- **No new mandatory dependency.** Halyard must stay fully useful with no
  producer attached. Nothing may require Binnacle, or any other producer.
- **No ROI claim.** The report states cost and outcome and who asserted the
  outcome. It does not multiply them into a value figure.

## Why this serves the consulting half

`docs/PRD-halyard.md` and the Attestable AI Work Appendix aim at evidence a
consultant can attach to an invoice. Today that evidence answers *what did
this cost*.

With an assured outcome signal it answers *what did this cost, what did it
produce, and who verified that independently* — while keeping the privacy
contract intact, because an outcome event carries no prompts, no transcripts
and no source.

That is a materially stronger appendix, and it is the half of Halyard's
thesis that is not yet built.

## Open questions

1. **Does Halyard interpret the change identifier, or only carry it?**
   The integration contract already preserves unknown `key=value` tokens
   verbatim, so a producer can emit `change_id` today with no change here. The
   question is whether Halyard should *group by* it — which is what makes cost
   across many implement-assess-remediate cycles addable.
2. **Which trust label applies?** An outcome event is asserted by a third
   party. `captured` implies Halyard observed it; `inferred` implies Halyard
   guessed. Neither fits. A new label, or a new dimension, or a producer
   attribution field alongside the existing label.
3. **Transport.** A new `o ` record type, or `key=value` extension tokens on
   the existing `s ` line, or a sidecar log. The line grammar's additive-only
   guarantee constrains this and should decide it.
4. **Does this reach the design-partner gate?** The author's own consulting
   work is arguably design-partner pull. Arguably it is an author wanting a
   feature. Worth deciding honestly rather than assuming.
