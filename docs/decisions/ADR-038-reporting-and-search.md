# ADR-038: Reporting and search

- **Status:** Accepted — the owner accepted the Phase 10 recommendations (P10-Q1…Q4)
- **Date:** 2026-12-02
- **Phase:** 10, branch `rhp-10`
- **Depends on:** the tenant ledger (ADR-008/028), B4 reports (ADR-037), Phase 6/7/9 data

## Decision

**Search.** One staff search screen (`/manage/search/`) across tenants, properties, units and leases.
The lease matcher is the desk's existing `lease_search`; each other domain gets one `Q` builder. It is
staff-only (`StaffRequiredMixin`) and links to the existing detail screens; it stores nothing.

**The six reports**, each a screen and a CSV download:

| Report | Reads | Period |
|---|---|---|
| Rent roll | units, current lease, rent and deposit | as of a date |
| Balances due | the ledger's `build_ledgers` / `totals` | as of a date |
| Payment history | recorded payments and reversals | chosen month |
| Lease expirations | `Lease.objects.expiring_within(days)` | window of days |
| Maintenance aging | unresolved maintenance requests by age | as of a date |
| Property occupancy | units with `Lease.objects.current()` | as of a date |

- **Who may export:** managers and above (`ManagerRequiredMixin`) — a rent roll is not tenant-facing.
- **Where a CSV goes:** a download from the report screen, with the same filters as the screen. Nothing
  is emailed.
- **A report is a screen:** no saved queries, no stored totals. Every figure comes from the same
  functions the ledger screens use, so a report cannot disagree with the screen it summarises.
- **Retired records stay reportable:** a property or unit out of service appears with a marker rather
  than vanishing.
- **Maintenance aging buckets:** 0–7, 8–30, 31+ days from `created_at`, unresolved statuses only.

## Alternatives rejected

- **Stored report tables/materialised totals:** the ledger's derived reading is the point (ADR-008).
- **Email delivery:** a data-protection surface with no requirement behind it.
- **A report builder/saved queries:** explicitly out of Phase 10's scope.

## Consequences

- New `apps/reports` app: search, the six builders, one generic report screen and CSV view.
- No schema change; no new dependency (standard-library `csv`, reused from the accounting pattern).
- Tests cover each search domain, each report's values against the ledger functions, CSV filters,
  authorization, and the retired markers.
