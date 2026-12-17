# ADR-047 — NNN source lifecycle and allocation snapshots

**Status:** Accepted, 2026-12-14
**Context:** After the E23 review, a generated annual NNN worksheet could be
disconnected from a lease activated later; draft and generated surfaces could show
different allocations; and changing building area could rewrite historical display.

## Decision

1. The generated `PropertyNnnPeriod` is the source for a unit's NNN amount for the
   period it covers. A lease activated or scheduled after generation resolves the
   saved unit share before rent is billed.
2. A missing share or area is an explicit activation exception, not a silent zero.
   An authorized zero must be represented by an explicit zero rate.
3. A generated rate applies only inside its source period. At period end without a
   replacement, NNN pauses and the missing period is surfaced to staff.
4. Staff may create a **carry-forward draft** from the previous period. It copies
   the prior tax/insurance/CAM figures, records its source, and is reviewed and
   generated through the normal worksheet flow; it does not post automatically.
5. Generation snapshots the total area, unassigned area and RHP monthly amount.
   Historical pages read the snapshot, never current property measurements.
6. Allocation rounds the monthly building amount once. Unit cents are assigned by
   area using a deterministic largest-remainder rule; the RHP residual is the
   remainder, so every surface reconciles to the same monthly total.
7. Draft editing is versioned and locked; a stale editor cannot overwrite a newer
   worksheet. Generated worksheets remain immutable after charges exist.
8. Manual lease-level NNN rates remain only for periods without a generated source.

## Consequences

- A later lease cannot bill rent and utilities without an NNN amount or a visible
  exception.
- Cards, Recoveries and worksheets use one projected answer.
- Generated history stays stable when physical areas are corrected later.
- Rollover is an explicit decision, not an accidental continuation.
