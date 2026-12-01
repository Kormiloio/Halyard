# v5.15 — Tasks

**Nothing here is started.** The change is gated behind the design-partner
rule in `docs/AI-work-intelligence.md`, and four questions must be answered
before a design is worth writing.

## Decide first

- [ ] Q4 — does this meet the design-partner gate, or is it the author
      wanting a feature? Answer honestly in `proposal.md` before anything else
      — *verified by:* the answer is written down and dated
- [ ] Q1 — does Halyard interpret `change_id` for grouping, or only carry it?
      — *verified by:* decided in `proposal.md` with the reasoning
- [ ] Q2 — trust label for a third-party assertion: new label, new dimension,
      or a producer attribution field beside the existing label
      — *verified by:* decided, and checked against the integration contract's
      promise that the existing trust *distinctions* stay stable
- [ ] Q3 — transport: new `o ` record, extension tokens on `s `, or a sidecar
      — *verified by:* decided, and checked against the additive-only
      guarantee for the line grammar

## Then

- [ ] Write `design.md`
      — *verified by:* it answers all four, and states what an outcome event
      may never contain
- [ ] Amend `docs/AI-work-intelligence.md` so the Work Quality Signals section
      records that an external producer removes the "from metadata alone"
      objection
      — *verified by:* the gate is restated accurately rather than deleted
- [ ] Confirm no change to `docs/integration-contract.md` is required, or
      specify the additive one that is
      — *verified by:* old lines still parse; unknown tokens still preserved

## Never

- [ ] Human-effort tracking is a permanent non-goal, not a deferred feature
      — *verified by:* stated in `design.md` when it is written
