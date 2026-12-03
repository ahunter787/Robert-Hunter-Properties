# Phase 10 — Reporting and search

**Status:** Building
**Milestone:** 6 — Reporting, search, and production hardening
**Specification:** `docs/harness/master-spec.md`, `PHASE 10 — REPORTING AND SEARCH`

## Scope as specified

Search across tenants, properties, units and leases; and reports for rent roll, balances due, payment
history, lease expirations, maintenance aging and property occupancy. Export CSV first, and PDF only where
it earns its keep.

## What exists today

Nothing yet — this phase has not been built. What it builds on:

- **Search has one working example:** `lease_search(term)` in `apps/ledger/services.py` matches a lease by
  unit, property and tenant name, and powers the ledger's search box. The pattern — one `Q` builder per
  domain, used by the list screen — is what this phase generalises.
- **The arithmetic a report needs is already derived**, not stored: `build_ledgers(...)`, `totals(...)`,
  `by_urgency(...)`, and `StatementMonth`/`StatementCharge` for payment history. A report is another
  reading of the same functions, which is how it cannot disagree with the screens.
- **The dimensions:** `Unit.square_feet` and the amenities list for sizing; `Property.is_residential` for
  classification; `LeaseStatus` and the term for expirations; `Lease.objects.current(...)` as the single
  definition of occupancy; retirement flags on properties and units so history stays reportable.
- **The audit table** for "who changed what, when".
- **The obligation from Phase 7:** maintenance aging needs the maintenance system, so that report lands
  after Phase 7 exists and is only as good as its data.

## Decisions that govern it

[ADR-038](../decisions/ADR-038-reporting-and-search.md) records the export path (CSV download, what each
column means), who may export (managers and above), the six reports and their period semantics, and the
rule that a report is a screen reading the ledger's own functions — not a saved query or a stored total.

## Extensions filed under this phase

None yet. Two things the phase guide marks as belonging here: **bedrooms and bathrooms** are used for
sizing and the rent roll, and **retired properties and units** must stay in reports as history.

## Acceptance criteria and evidence

Not yet met — the phase is unbuilt. From the specification, with the test this record adds:

- [ ] Search finds a tenant, property, unit or lease by any of the names a person would type, and never
      crosses a tenancy boundary
- [ ] Each report exists as a screen and exports to CSV
- [ ] A report's figures equal the corresponding screen's figures, because both call the same functions
      (`make test` should prove this rather than a person comparing two pages)
- [ ] A retired property or unit appears in historical reports with a marker, not missing

## Deliberately not here

A report builder, scheduled email digests, and dashboards (Phase 9). PDF is deferred until a specific
document earns it — the first candidate is a statement or receipt from Phase 6.

## Known gaps and defects

Nothing is broken — this phase does not exist yet. The gap it fills: RHP cannot answer "what is the rent
roll", "what is due", or "which leases expire this quarter" without reading screens one at a time.

## Open questions for the owner

| # | Question | My recommendation | Your answer |
| --- | --- | --- | --- |
| P10-Q1 | Which reports will you actually use monthly, and which are wishful? | Handled by ADR-038: all six report screens and exports. | **All six** — accepted |
| P10-Q2 | Who may export money data — managers, or admins only? | ManagerRequiredMixin, as the ledger and accounting reports already use. | **Managers and above** — accepted |
| P10-Q3 | Where does a CSV go when it is exported — download, or emailed? | A download from the report screen, matching the accounting exports. | **Download** — accepted |
| P10-Q4 | Do you need reports for a **period** (this month, this quarter), or always "as of now"? | Occupancy/balances as-of; money reports for a chosen month. | **Both** — accepted |

## How to verify it

Not yet. When built: run each report, export it, and check the totals against the ledger screens they were
derived from.
