# ADR-041 — Owner and Operations workspaces

**Status:** Superseded in part by [ADR-044](ADR-044-shared-team-and-purpose-workspaces.md) · 2026-12-12
**Related:** [UX review](../design/ux-december-2026.md) · [E21](../extensions/E21-workflow-pilots-and-return-path.md) · [E22](../extensions/E22-owner-and-operations-workspaces.md) · [E19](../extensions/E19-ownership-records-and-financial-visibility.md) · [ADR-040](ADR-040-move-out-workspace.md)

## Context

The December 2026 UX review settled the experience contract: Robert needs a business overview and an
Operations switch; Austin needs a daily queue; tenants need a phone-first home. It also confirmed the
finance boundary for managers and administrators. The review explicitly rejected making SUPERADMIN mean
"business landing page": the landing page must be an explicit account preference.

## Decisions

1. **Landing preference.** `User.landing_workspace` stores `OPERATIONS` (default) or `BUSINESS`. A data
   migration gives existing superadmin accounts `BUSINESS` once; new accounts start on Operations. The
   Business overview is still SUPERADMIN-only server-side. A `?workspace=` switch changes the current
   view without changing the stored preference.
2. **Business overview.** Attention first (decision needed / awareness), five-property summary, four
   metrics, portfolio occupancy and past due, book cash and deposit liability. Routine work stays in
   Operations. Attention is derived from existing records; no approval model and no dollar/aging
   thresholds yet.
3. **Operations Today.** Past-due accounts, new maintenance, upcoming renewals and unread messages, plus a
   work queue linking to canonical records; all previous counts remain available under *All counts*.
4. **Navigation.** Today, Properties, Tenancies, Rent & Payments, Expenses & Recoveries, Maintenance,
   Inbox; Reports shared and Search global. The remaining destinations sit under Administration. The
   owner's business navigation is Business overview, Portfolio, Rent & Payments, Finances and Reports.
5. **Finance boundary (E19-Q7).** Managers receive authorized operating records, reports and CSVs —
   tenant balances, payments, vendor bills, maintenance costs and recoveries. Journals, journal exports,
   company statements, shared-bank statements and reconciliation are administrator-only. Enforcement is
   server-side on totals, drill-downs, direct URLs and exports.
6. **Finances is read-only.** The owner page reports configured bank accounts and the deposit liability;
   it creates no account and performs no reconciliation.
7. **Visual language.** The live design tokens follow the review mockups: warm canvas, white cards, forest
   shell, 12px cards, compact badges and tabular money. The owner overview breathes; Operations is denser.
8. **No OWNER role.** The same account, role and object permissions apply in both staff experiences.

## Consequences

- Hub and navigation tests change intentionally; every old route remains reachable.
- The Business overview cannot show "material collections" or large-spend decisions until thresholds are
  agreed; the first version shows lease renewal and insurance decisions plus high-priority work.
- E19-B is implemented for the confirmed boundary; E19-A ownership records remain a separate slice.
- Phase 11 still owns live payments; the tenant AutoPay card is explicitly a future feature.
