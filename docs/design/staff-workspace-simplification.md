# Staff workspace simplification

**Status:** Confirmed in direction by [ADR-044](../decisions/ADR-044-shared-team-and-purpose-workspaces.md); the current tree restored the old Properties/Units screens at the owner's request. The one-team direction is accepted; implementation details move to E23.
**Evidence:** [Role capability matrix](../security/role-capability-matrix.md)

## The problem

RHP currently has two staff presentations:

- Robert: Business overview, Business navigation, owner-only Finances, a workspace switch and a saved
  landing preference.
- Austin: Operations/Today, Properties/Tenancies/Rent & Payments/Expenses & Recoveries, and a different
  navigation shape.

The server does not actually have two staff capability sets. Both roles pass the same
`ManagerRequiredMixin` for portfolio, tenancy, money, recovery, maintenance, inbox and operating reports.
The split is presentation-level and adds paths, state, tests and navigation branches for information both
people can already see.

See the matrix for the two real distinctions: company-private finance/ownership and destructive/account
administration, both Admin+ (with role changes SUPERADMIN-only).

## Proposed target

### One staff home

`Today` for SUPERADMIN, ADMIN and MANAGER. It shows the shared attention queue, portfolio summary and
work queue. No second Business overview, no workspace switch, no owner-only Finances page.

Useful owner cash/private finance moves to the Admin+ Accounting overview, where it is already gated.

### One staff navigation

```
Today
Portfolio
Tenancies
Rent & Payments
Expenses & Recoveries
Maintenance
Inbox
Reports
Administration
  Accounting        (Admin+)
  Ownership         (Admin+ when built)
  Documents
  People
  Timeline
  Insurance
  Announcements
  Search
```

The same labels and screens serve both Robert and Austin. Admin+ items are the only conditional entries;
the page itself is the same canonical workflow.

### Role gates kept

- **Manager+**: portfolio, tenancies, rent/payments, recoveries, maintenance, inbox, operating reports.
- **Admin+**: accounting workspace, journals, statements, bank reconciliation/statements, exports,
  financial start, ownership, destructive deletes, document/attachment removal.
- **SUPERADMIN**: role changes and site administration (plus the Admin+ set).
- Tenant and maintenance scopes unchanged.

## What would be removed

| Surface | Files / routes |
|---|---|
| Owner/operations split | `User.landing_workspace`, migrations `0006`/`0007`, `staff_workspace` session state, `WorkspaceSwitchView`, `manage:workspace-switch`, `templates/components/workspace_switch.html` |
| Owner home | `dashboard/business_overview.html`, `FinancesView`, `manage:finances`, `templates/dashboard/finances.html`, landing-preference view/route/template |
| Owner navigation branch | `owner_business` branch in `apps/common/context_processors.py`; business-vs-operations tests |
| Duplicate owner tests | `tests/test_ux_workspaces.py` business/switch cases, `tests/design/...` where applicable |

`ManageHomeView` should render the shared `operations_today.html` for every manager-or-above account.
The workspace switch and the `templates/management/home.html` branch go away.

## Migration and retirement rules

- Remove `landing_workspace` with a migration; the field exists only for the fork.
- Retire the switch/Finances/Business routes with redirects or removal and tests.
- Update the retirement ledger and PR checklist.
- Supersede ADR-043 (sticky workspace) and update ADR-041/E22 to the single-shell decision.
- Update the role matrix if the final gates change.

## Tests for the follow-up implementation

- SUPERADMIN and MANAGER receive the same nav labels for all shared items and the same pages.
- SUPERADMIN has Admin+ items; MANAGER does not, and the backing URLs return 403.
- No `/manage/finances/`, `/manage/workspace/...`, `/manage/landing/` or Business overview remains.
- Direct record links and tenant portal unaffected.
- Existing operational tests continue to pass.
- Full gate and ecosystem verify.

## Decisions needed before Phase 2

- Confirm removing the owner-only Finances page and moving any figures to Accounting.
- Confirm the shared home is Today (rather than a renamed Business overview).
- Confirm `ADMIN` remains the delegated Admin+ role; only role changes/site administration are
  SUPERADMIN-specific.
- Confirm no owner-only operational information is hidden from managers beyond the two Admin+ gates.

No code should change until these are agreed against the matrix.
