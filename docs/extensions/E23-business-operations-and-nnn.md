# E23 — Business Operations, team access and NNN

**Status:** Approved — owner direction recorded 2026-12-12; implementation plan next
**Kind:** Core-semantic and presentation — one team, two purpose workspaces, and a property-level NNN model
**Register:** `docs/extensions.md` §18
**Decisions:** [ADR-044](../decisions/ADR-044-shared-team-and-purpose-workspaces.md) · [ADR-045](../decisions/ADR-045-annual-nnn.md)
**Design:** [Business Operations and NNN](../design/business-operations-nnn.md)

## What this is

The next RHP direction after the December UX review. It replaces the owner/manager split with **one team**,
keeps the green/blue visual language as two **purposes**, and gives NNN its own property-level annual
calculation instead of treating it as another manually staged lease rate.

This record captures direction. It does not authorize code until the implementation plan is approved.

## 1. One team, identical work

- Robert (SUPERADMIN) and Austin (MANAGER) have **identical navigation, screens, actions and data scope**.
- The only visible difference is a small **Owner** flag on Robert.
- No owner-only navigation branch, landing preference, workspace switch or separate manager dashboard.
- Tenant and maintenance scopes remain separate as before.
- Underneath: Robert is the sole owner of the LLC and the bank accounts; Austin is a paid consultant
  tracked for **1099-NEC** purposes. Those facts live in Business Operations records, not in a role-gated
  UI. Both team members can work those records.
- This supersedes the earlier E19 owner/manager confidentiality split between Robert and Austin.

## 2. Green and blue are purposes, not roles

- **Green — Landlord:** properties, units, tenants, leases, files, maintenance and the property/unit
  context. Forest shell, warm ivory canvas, serif display headings.
- **Blue — Business Operations:** property-level NNN calculation, recoveries, banking, income/expenses
  and reports. Navy shell, cool pale canvas, blue actions.
- **One toggle, on Overview only**, visible to both. It is not repeated in the global header or sidebar.
- Green property cards contain the blue recovery slice. Opening a blue record from a green property or
  unit uses the blue language and returns to the originating green context.
- Keep the existing design language, typography, color system and status colors. Do not invent a new
  visual system.
- No Reviewed state for now; use the existing posting state and current workflow.

## 3. NNN model

NNN is a **property-level annual calculation**, not a per-lease manual guess.

**Components:** property taxes + insurance + CAM/maintenance. CAM/maintenance may be zero but is always
part of the calculation.

**Allocation:** proportional to unit rentable square footage. Vacant units' shares are automatically
carried by RHP. No common areas are currently modeled; add an access rule only if common areas are later
introduced.

**Period:** updated in November, effective **December 1**, and continuous through the following November.
The owner will confirm the period with Robert; design against Dec 1–Nov 30 for now.

**Finality:** the monthly estimate is final. No year-end true-up or reconciliation.

**Monthly amount:** annual NNN total × (unit square feet / total rentable square feet) ÷ 12. Use monthly
amounts normally. Use daily proration only for the first partial month of a new lease.

**Square footage:** required at initial unit setup; validate again when a lease is attached/activated as
a safety net. Backfill existing units. The denominator is all rentable square footage, including vacant
units.

**Exceptions:** none at the NNN calculation level. Concessions and adjustments are downstream, entered
manually by a manager, logged, and visible to the tenant and the team.

**NNN maintenance vs unit maintenance:** property-wide NNN maintenance is folded into NNN. Additional
maintenance expense recoveries such as lawn mowing or sidewalk repair can be assigned to a unit and shown
as separate unit-specific recoveries.

## 4. Generate NNN

- Minimum: a manual **Generate NNN** workflow in the blue Business Operations workspace.
- Property-level annual record: taxes, insurance, CAM/maintenance, period, totals and source documents.
- Show a preview of each unit's monthly share and the RHP vacancy share before generating.
- Generation stages/updates the lease NNN amounts effective December 1; it does not create tenant charges.
- Stored documentation: property-tax bills, insurance declarations and CAM/maintenance support, linked
  so accounting/reporting can retrieve copies automatically.
- Stretch: an external AI side job produces a CSV/key-value import; RHP validates and autofills. The app
  does not scrape public tax data or insurer portals itself.

### Recommended import

```text
property,period_start,period_end,property_tax,insurance,cam_maintenance,note,tax_document,insurance_document,maintenance_document
```

Validation: known property, valid Dec 1–Nov 30 period, non-negative decimal amounts, every unit has
positive square footage, total rentable area exists, duplicate property/period rejected, documents
attached or explicitly absent, and preview reviewed before commit.

## 5. Tenant invoice

The tenant sees only their own amounts:

1. Base Rent
2. **NNN** — property taxes, insurance and property-wide NNN maintenance/CAM together
3. Unit-specific Expense Recoveries

The former separate “Maintenance” line is folded into NNN; unit-assigned maintenance recoveries remain
separate. The tenant does **not** see RHP's share, other tenants' shares, the allocation math or the
per-square-foot calculation.

The green property/unit view shows staff the NNN breakdown. Blue holds the property-level calculation.

## 6. Business records

Business Operations records include:

- The owning entity: **Robert Hunter Properties, LLC**; Robert is the sole owner.
- The bank accounts, which are Robert's.
- Austin's consultant relationship and **1099-NEC** tracking: payments, annual totals and documentation.
- Property-level NNN worksheets and source documents.

Both team members share access. Tenant and staff privacy boundaries are unchanged.

## 7. Implementation slices (to be planned)

1. **E23-A — Shared team access and owner flag.** Remove owner/manager navigation and permission
   distinctions for the team; add the Owner flag; retire the workspace switch/landing preference.
2. **E23-B — Green Properties/Units overhaul.** Expandable property cards, unit popout, full-page unit,
   property/unit NNN and recovery context; preserve old routes during review.
3. **E23-C — Blue Business Operations.** Overview-only toggle, blue shell, recoveries and NNN workspace.
4. **E23-D — NNN annual worksheet and Generate NNN.** Components, documents, allocation preview,
   effective Dec 1 output; no true-up.
5. **E23-E — Tenant NNN line + business records.** Tenant invoice line, 1099-NEC/consultant records,
   ownership/bank records.

## Open items

- Confirm the NNN period with Robert.
- Confirm 1099-NEC workflow details (payment records, annual total, form/document output).
- Confirm import format and validation fields.
- Common-area treatment only if common areas are introduced.

## Deliberately not built

No reviewed workflow, no NNN true-up, no automatic scraping, no new role, no owner-only navigation, no
tenant access to allocation details.
