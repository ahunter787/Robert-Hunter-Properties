# E22 — Owner and Operations workspaces

**Status:** Building, superseded in part — the owner/operations split is replaced by [E23](E23-business-operations-and-nnn.md)/[ADR-044](../decisions/ADR-044-shared-team-and-purpose-workspaces.md). The tenant, tenancy, reporting and shared records work remains.
**Kind:** Presentation — distinct starting points on one account and permission model
**Register:** `docs/extensions.md` §17
**Related:** [UX review — December 2026](../design/ux-december-2026.md) · [E21](E21-workflow-pilots-and-return-path.md) · [E19](E19-ownership-records-and-financial-visibility.md) · [E11](../design/implementation.md) · [E9](../decisions/ADR-021-plain-language-interface.md)

## What this is

After the pilots prove the return-path standard, give each person a starting point matched to their work:

- **Robert** — a Business overview by default, with a labeled switch to the Operations workspace Austin
  uses. This is a presentation on his existing SUPERADMIN account, not a sixth role.
- **Austin and staff** — an Operations home with Today's actionable work, then Properties, Tenancies, Rent &
  Payments, Maintenance and Inbox. Reports and search stay global utilities.
- **Tenants** — a phone-first Home, Rent & Payments, My lease, Repairs and Messages.

The same records and server-side permissions remain authoritative in both staff experiences.

## Slices

### E22-A — Business overview

Needs attention leads (decision needed, for awareness), followed by the five-building summary. Cash figures
distinguish usable money from deposits held for tenants. The top switch opens Operations; direct links can
still open their destination when autho­rized. Empty states say there is nothing needing attention; they do
not invent activity.

### E22-B — Operations Today

A work queue whose rows link to a concrete record and next action, preserving the original filters and a
return path. Includes tenant-business-impacting events Austin is handling and routine scheduled work.
Uses existing maintenance, arrears, lease and property records.

### E22-C — Tenant phone-first navigation

Home, Rent & Payments, My lease, Repairs, Messages; current/upcoming/overdue/pending/returned states;
multiple/former/upcoming tenancy cases; statement and manual payment instructions until Phase 11.

### E22-D — Verification

Role accounts for manager, administrator, tenant and maintenance; direct URLs, exports, filters, search,
keyboard use, Back, bookmarks and 1440/390 layouts. Server authorization is tested, not menu visibility.

## Dependencies and open questions

- **E21-Q1…Q3** (attention inclusion, Operations menu, dashboard replacement) must be answered first.
- **E19-Q7** (manager journal read access) must be answered before any finance content in the overview.
- E19-Q4 already keeps shared-bank reconciliation and statement exports with administrators.
- Phase 11 owns live payments; this workspace shows statement/manual instructions until then.

## Deliberately not built

A new OWNER role or owner portal; a React/SPA shell; new analytics; approvals; changes to ledger,
accounting, tenancy or document permissions; removing existing routes with no successor.

## How to verify it

Both staff experiences under the same account and permissions; role/direct-URL tests; a walkthrough from
attention item to source record and back with filters preserved; phone-width tenant and staff checks; full
repository gate and records update before release.


## Implementation notes (2026-12-12)

The landing preference is stored on the account (existing superadmins default to Business; new accounts
to Operations). Business overview, Operations Today, the role-aware navigation, the read-only Finances
page and the tenant phone-first home are implemented. The E19-Q7 boundary is enforced.

The records-in-context follow-up replaced the legacy property list/detail/unit pages with a Portfolio hub
and property/unit/tenancy workspaces; the tenancy now carries Documents, Insurance and History alongside
its ledger. The old property shell, navigator and pagination partial are retired; see the
[retirement ledger](../design/ux-retirement-ledger.md) and [ADR-042](../decisions/ADR-042-records-in-context.md).
The staff workspace is stored in the session ([ADR-043](../decisions/ADR-043-sticky-workspace.md)): opening Portfolio from Business keeps the Business navigation, and the top switch changes the shell without changing the saved landing preference. The Money workflow now has a Rent & Payments hub whose rows open the tenancy ledger, and an Expenses &
Recoveries hub with portfolio/property scope plus Vendor bills and AP aging. Maintenance is a work queue
whose request record carries property/unit/tenancy links; the Inbox conversation carries the same links.
Old money and maintenance shells were retired. The tenant lease now carries shared documents, insurance
state and the history/messages entry points. The Properties/Units workspace was rolled back at the owner's request; the old property/unit screens are restored. Reports is one shared hub with scoped search and download;
site administration remains a separate authorized utility. Visual review at 1440 and 500 widths is in `docs/design/artifacts/ux-2026-12/`; owner walkthrough
remains.
