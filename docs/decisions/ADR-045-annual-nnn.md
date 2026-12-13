# ADR-045 — Annual property-level NNN

**Status:** Accepted · 2026-12-12
**Related:** [E23](../extensions/E23-business-operations-and-nnn.md) · [Business Operations and NNN](../design/business-operations-nnn.md) · [E10](../extensions/E10-property-accounting.md)

## Context

NNN is currently a manually staged per-lease monthly rate. RHP calculates it annually from property
taxes, insurance and CAM/maintenance; the tenant-facing invoice needs a simple NNN line, and the
Business Operations workspace needs the property-level calculation and source documentation.

## Decision

1. A property-level annual NNN record holds **property taxes + insurance + CAM/maintenance** for a
   period. CAM/maintenance may be zero.
2. The annual total is allocated by **unit rentable square footage / total rentable square footage**.
   Vacant units' shares are automatically carried by RHP.
3. Period: updated in November, effective **December 1**, continuous through the following November.
   Robert must confirm the period; the design assumes Dec 1–Nov 30.
4. The monthly estimate is **final**; no true-up or reconciliation.
5. Monthly amount normally = annual total × unit share ÷ 12. Daily proration applies only to the first
   partial month of a new lease.
6. Unit square footage is mandatory at setup and checked again at lease activation. The denominator
   includes vacant rentable area.
7. **Generate NNN** is a blue Business Operations action. It previews unit shares and RHP vacancy share,
   then stages lease NNN amounts effective Dec 1; it does not post tenant charges.
8. Source property-tax, insurance and CAM/maintenance records and documents are stored for accounting.
9. Tenant invoice: Base Rent; **NNN (taxes + insurance + property maintenance/CAM)**; unit-specific
   expense recoveries. The tenant never sees RHP or other tenants' allocation math.
10. NNN allocation exceptions are not modeled; concessions or adjustments are downstream manual entries,
    logged and visible to the tenant and team.

## Consequences

- The current per-lease NNN rate becomes the generated output, not the source of truth.
- A new property-level NNN record and document links are required in the implementation.
- Existing units missing square footage must be backfilled; setup and activation need validation.
- No reviewed state and no true-up are introduced.
