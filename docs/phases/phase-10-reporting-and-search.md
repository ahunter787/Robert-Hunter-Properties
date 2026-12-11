# Phase 10 — Reporting and search

**Status:** Complete
**Milestone:** 6 — Reporting, search, and production hardening
**Merged:** `62ab076` — merged into `main` with E10/E20/E6 on 2026-12-11
**Specification:** `docs/harness/master-spec.md`, `PHASE 10 — REPORTING AND SEARCH`

## Scope as specified

Search across tenants, properties, units and leases; and reports for rent roll, balances due, payment
history, lease expirations, maintenance aging and property occupancy. Export CSV first, and PDF only where
it earns its keep.

## What exists today

Delivered and merged to `main` (phase commit `62ab076` on `rhp-10`):

- **One staff search** at `/manage/search/` across tenants, properties, units and leases. The lease
  matcher reuses `lease_search`; each other domain has one `Q` builder. Staff-only
  (`StaffRequiredMixin`), results link to the existing records, nothing is stored.
- **Six reports**, each a screen and a CSV download from the same data: rent roll, balances due, payment
  history, lease expirations, maintenance aging and property occupancy. Retirement is rendered as a
  marker rather than dropping records.
- **The report toolbar**: a compact filter segment on the left and a right-aligned Download segment; the
  AR aging Summary/Detail toggle is the last row of its filter segment.
- **One Reports destination** in the left navigation, organised by purpose: Financial statements;
  Receivables and payables; Accounting and audit; Property operations; Maintenance; Tax and ownership.
- **ADR-038** records the report set, CSV path, permissions, period semantics and the rule that a report
  is a reading of the ledger/property functions, not a stored total.
- Tests in `tests/reports/` (search across four domains, each report against its source functions, CSV
  filters, authorization, retired markers) and the navigation tests updated for the new items.

## Decisions that govern it

[ADR-038](../decisions/ADR-038-reporting-and-search.md) records the export path (CSV download, what each
column means), who may export (managers and above), the six reports and their period semantics, and the
rule that a report is a screen reading the ledger's own functions — not a saved query or a stored total.

## Extensions filed under this phase

None yet. Two things the phase guide marks as belonging here: **bedrooms and bathrooms** are used for
sizing and the rent roll, and **retired properties and units** must stay in reports as history.

## Acceptance criteria and evidence

Met on `rhp-10`, verified by `make test` (1487 passed at the merged main tip):

- [x] Search finds a tenant, property, unit or lease by any of the names a person would type, and never
      crosses a tenancy boundary — `tests/reports/test_search.py`, plus tenant 403 tests.
- [x] Each report exists as a screen and exports to CSV — six builders, six screens, `?format=csv`.
- [x] A report's figures equal the corresponding screen's figures, because both call the same functions —
      balances due reads `ledger_rows`; payment history reads the recorded payments; occupancy reads
      `Lease.objects.current(...)`; `tests/reports/test_reports.py` asserts the values.
- [x] A retired property or unit appears in historical reports with a marker, not missing — rent roll and
      occupancy tests cover "Out of service".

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

On the merged code: open `/manage/reports/`, run each report, download its CSV, and compare the totals
with the ledger screen it was derived from. `make test` covers the equality; the manual pass is for the
reader's confidence, not correctness. Search is at `/manage/search/` and is staff-only.

