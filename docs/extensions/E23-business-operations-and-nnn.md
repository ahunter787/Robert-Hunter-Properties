# E23 — Business Operations, team access and NNN

**Status:** Building on `rhp-e23` — E23-A/B/C and the NNN worksheet/lifecycle are implemented, together with the approved shared staff styling, the Individual Tenancy workspace and the contact focus card. E23-E business records and the final audit/open items remain. The clean `rhp_live` environment is active with Robert/Austin accounts.
**Kind:** Core-semantic and presentation — one team, two purpose workspaces, and a property-level NNN model
**Register:** `docs/extensions.md` §18
**Decisions:** [ADR-044](../decisions/ADR-044-shared-team-and-purpose-workspaces.md) · [ADR-045](../decisions/ADR-045-annual-nnn.md)
**Design:** [Business Operations and NNN](../design/business-operations-nnn.md)

## What this is

The next RHP direction after the December UX review. It replaces the owner/manager split with **one team**,
keeps the green/blue visual language as two **purposes**, and gives NNN its own property-level annual
calculation instead of treating it as another manually staged lease rate.

This record captures the direction and the current implementation state. The green portfolio, NNN,
proration and archive filters are implemented on the preview branch. The clean development environment
is separate from the previous synthetic database, which was backed up before removal.

## 1. One team, identical work

- Robert (SUPERADMIN) and Austin (MANAGER) share one staff shell and one set of records. Both
  Landlord and Business Operations bands are visible where their permissions allow. Austin's
  financial access remains the Operating scope; company banking, journals, close and full financial
  reports are Robert's.
- The only visible difference is a small **Owner** flag on Robert.
- No owner-only navigation branch, landing preference, workspace switch or separate manager dashboard.
- Tenant and maintenance scopes remain separate as before.
- Underneath: Robert is the sole owner of the LLC and the bank accounts; Austin is a paid consultant
  tracked for **1099-NEC** purposes. Those facts live in Business Operations records, not in a role-gated
  UI. Both team members can work those records.
- This supersedes the earlier E19 owner/manager confidentiality split between Robert and Austin.

## 2. Green and blue are purposes, not roles

- **Green — Landlord:** properties, units, tenants, leases, files, maintenance and the property/unit
  context. Forest shell, warm ivory canvas and the approved shared staff typography (system UI,
  sentence-case 21px card titles; no serif/DM Sans display family).
- **Blue — Business Operations:** property-level NNN calculation, recoveries, banking, income/expenses
  and reports. Navy shell, cool pale canvas, blue actions, same approved staff typography.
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
3. **E23-C — Blue Business Operations.** One persistent two-band sidebar, Overview-only switch,
   blue Business Operations shell, Recoveries with NNN and utilities, and permission-aware Accounting
   tabs. See [domain navigation](../design/domain-navigation.md) and
   [ADR-046](../decisions/ADR-046-domain-band-navigation.md).
4. **E23-D — NNN annual worksheet and Generate NNN.** Components, documents, allocation preview,
   effective Dec 1 output; no true-up.
5. **E23-E — Tenant NNN line + business records.** Tenant invoice line, 1099-NEC/consultant records,
   ownership/bank records.

## Current implementation state — 14 December 2026

- **E23-A/B/C** — one staff team and Owner flag; persistent Landlord/Business Operations bands;
  expandable green property cards, unit popout and workspace; blue Recoveries/Accounting with
  permission-aware tabs; the domain shell and route retirement are recorded in ADR-046 and the
  route-retirement ledger.
- **E23-D** — property-level annual NNN worksheet/lifecycle and Generate NNN; ADR-047 is the
  corrective source-lifecycle decision. Validation, preview and allocation evidence are covered by
  the E23 tests.
- **Individual Tenancy** — the approved Phase 1 workspace: open identity, term card with next-change
  delta/result, Current agreement with selected bill/NNN/unit recoveries, Rent & Payments, restored
  Recent activity, money-tab Account details and the contact focus modal. See
  [tenancy workspace](../design/tenancy-workspace.md) and
  [Phase 1 reference](../design/phase-1-individual-tenancy.md).
- **Approved shared styling** — system UI, 12px record cards, 17/16/15 reading roles, 21px
  sentence-case titles and the approved colour/bar system; see
  [approved shared staff style](../design/approved-shared-staff-style.md).
- **Property-card radius** — adopted 12px on 14 December 2026 for both the portfolio disclosure
  card and the static property record card; the shared style now carries that value.
- **Still building** — E23-E (tenant NNN line, 1099-NEC/consultant, ownership and bank business
  records), the remaining NNN/import open questions below, E3 adjustments (no verified chain; no
  demo UI shipped) and the Phase 2 Tenancy directory.

## Open items

- Confirm the NNN period with Robert.
- Confirm 1099-NEC workflow details (payment records, annual total, form/document output).
- Confirm import format and validation fields.
- Common-area treatment only if common areas are introduced.

## Deliberately not built

No reviewed workflow, no NNN true-up, no automatic scraping, no new role, no owner-only navigation, no
tenant access to allocation details.


## 8. Clean environment

The previous synthetic database was backed up with `pg_dump` and its media volume was archived before
the reset. The active development database is now **`rhp_live`**; it contains only the migrations and the
two team accounts.

The team accounts were created with:

```bash
python manage.py bootstrap_team
```

- **Robert** — `robert`, `SUPERADMIN`, Owner and team capability, site staff.
- **Austin** — `austin`, `MANAGER`, team capability, not site staff.

The command creates no properties, units, people, leases, charges, NNN periods or demo balances. The
owner enters the real portfolio manually through the portal. Email addresses and passwords are supplied
at the prompt (or through environment variables) and are not stored in the repository.

The old synthetic database was dropped after the new environment passed smoke checks. The database dump
and media archive remain in the local, gitignored `backups/` directory for rollback.


## Audit remediation

The December 2026 independent review found NNN activation, allocation, recovery,
navigation, cleanup and query-growth defects. The corrective decisions are in
[ADR-047](../decisions/ADR-047-nnn-source-lifecycle.md); the route dispositions are in
[route-retirement-ledger](../design/route-retirement-ledger.md).

## Related E3 discovery

The 17 December 2026 decisions approve the expanded [E3 Lease Amendments and Concessions scope](E3-lease-amendments-and-concessions.md) and its first increment: WP1 plus a staff-only, read-only prospective rent preview from WP2. E3 is Next; nothing is implemented yet. WP3 technical investigation may proceed, but its implementation requires later approval. E3 changes no E23 NNN source, rate, vacancy share, allocation or worksheet behavior. E3 and E23 remain separate: E23 is building on `rhp-e23`.
