# Role capability matrix

**Status:** Historical study — superseded for the Robert/Austin pair by [ADR-044](../decisions/ADR-044-shared-team-and-purpose-workspaces.md) (one team, owner flag only; tenant/staff scopes unchanged)
**Scope:** management portal (`/manage/`), Django site administration and tenant portal
**Method:** static audit of URL patterns, view classes and mixins, service-level checks and template
branches, plus read-only GET probes for a manager, a temporary admin and the superadmin. No records were
created or changed by the probes; the temporary admin account was removed afterwards.

## Roles and gates

| Role | Meaning |
|---|---|
| `SUPERADMIN` | Owner; all management capabilities and superadmin-only surfaces |
| `ADMIN` | Delegated administration; all operating and company-accounting work, not the owner-only switch/Finances/role changes |
| `MANAGER` | Runs the portfolio and operating money; no company-private accounting, ownership or destructive administration |
| `MAINTENANCE` | Assigned maintenance work only |
| `TENANT` | Own tenancy portal only |

Gate definitions in [`apps/accounts/permissions.py`](../../apps/accounts/permissions.py):

- `StaffRequiredMixin` — any staff role.
- `ManagerRequiredMixin` — `MANAGER`, `ADMIN`, `SUPERADMIN`.
- `AdminRequiredMixin` — `ADMIN`, `SUPERADMIN`.
- `SuperadminRequiredMixin` — `SUPERADMIN` only.
- `TenantAreaMixin` — tenant only; staff are redirected to management.

A SUPERADMIN passes every role gate because `is_superuser` is checked first.

## Capability matrix

**Full** = create/update/complete; **Operate** = permitted day-to-day actions; **Read** = read-only;
**Scoped** = only records authorized by tenancy/assignment; **Deny** = server-side 403/404.

| Capability | MANAGER | ADMIN | SUPERADMIN | MAINTENANCE | TENANT |
|---|---|---|---|---|---|
| Today / staff home | Full | Full | Full | Assigned-work view | Own home |
| Business overview / workspace switch | Deny (only Operations) | Deny | Full | Deny | Deny |
| Portfolio and properties | Full | Full | Full | Deny | Deny |
| Create/edit property | Yes | Yes | Yes | Deny | Deny |
| Delete/toggle property | Toggle only¹ | Full | Full | Deny | Deny |
| Units and unit details | Full | Full | Full | Deny | Deny |
| Delete unit | Deny | Yes | Yes | Deny | Deny |
| Tenancies / leases | Full | Full | Full | Deny | Own |
| Create/edit/activate/end tenancy | Yes | Yes | Yes | Deny | Deny |
| Move-out, settlement, reopen | Yes | Yes | Yes | Deny | Own read |
| Delete lease | Deny | Yes | Yes | Deny | Deny |
| Rent & Payments / ledger | Full | Full | Full | Deny | Own statement |
| Charges, payments, adjustments, reversals | Yes | Yes | Yes | Deny | Deny |
| Statements, deposits, move-out money | Yes | Yes | Yes | Deny | Own read |
| Expense recoveries | Full | Full | Full | Deny | Deny |
| Vendor bills | Full (vendor-bills section) | Full | Full | Deny | Deny |
| Accounting overview / journals / chart | Deny | Full | Full | Deny | Deny |
| Opening balances, financial start | Deny | Yes | Yes | Deny | Deny |
| Bank accounts, statements, reconciliation | Deny | Full | Full | Deny | Deny |
| Company statements (income, balance, cash, Schedule E, trial balance) | Deny | Full | Full | Deny | Deny |
| Operating reports and CSVs | Full | Full | Full | Deny | Deny |
| Journal exports / accountant exports | Deny | Full | Full | Deny | Deny |
| Ownership records | Deny | Planned Admin+ | Planned | Deny | Deny |
| Documents list/view/upload | Full | Full | Full | Scoped attachments | Own shared docs |
| Remove document/attachment | Deny | Yes | Yes | Deny | Deny |
| People / contacts | Full | Full | Full | Deny | Own profile |
| Timeline / insurance / announcements | Full | Full | Full | Deny | Own |
| Maintenance queue and request record | Full | Full | Full | Assigned / update | Own requests |
| Inbox / conversations | Full | Full | Full | Deny | Own |
| Tenant accounts list/invite/toggle | Full | Full | Full | Deny | Deny |
| Change another account's role | Deny | Deny² | Yes | Deny | Deny |
| Activity history | Full³ | Full³ | Full | Deny | Deny |
| Finances owner page | Deny | Deny | Yes | Deny | Deny |
| Site administration (`/admin/`) | Deny (not staff) | Optional `is_staff` | Yes | Deny | Deny |

¹ Property/unit/lease deletion is `AdminRequiredMixin`; managers can toggle service state, not delete.
² `TenantRoleChangeView` is declared `AdminRequiredMixin` but explicitly raises for non-superadmins, so the effective rule is SUPERADMIN.
³ Managers see activity but role-change events are hidden from non-superadmins (`apps/dashboard/activity.py`).

## Runtime probe (2026-12-12)

Read-only GET probes against the development database:

| Route | MANAGER | ADMIN | SUPERADMIN |
|---|---|---|---|
| `/manage/` | 200 | 200 | 200 |
| `/manage/properties/` | 200 | 200 | 200 |
| `/manage/leases/` | 200 | 200 | 200 |
| `/manage/ledger/` | 200 | 200 | 200 |
| `/manage/responsibilities/` | 200 | 200 | 200 |
| `/manage/maintenance/` | 200 | 200 | 200 |
| `/manage/communications/` | 200 | 200 | 200 |
| `/manage/reports/` | 200 | 200 | 200 |
| `/manage/search/` | 200 | 200 | 200 |
| `/manage/documents/` | 200 | 200 | 200 |
| `/manage/people/` | 200 | 200 | 200 |
| `/manage/timeline/` | 200 | 200 | 200 |
| `/manage/insurance/` | 200 | 200 | 200 |
| `/manage/accounting/` | 403 | 200 | 200 |
| `/manage/accounting/bills/` | 302 → vendor-bills | 302 → vendor-bills | 302 → vendor-bills |
| `/manage/accounting/journals/` | 302 → restricted section | 302 → section | 302 → section |
| `/manage/accounting/reports/income/` | 403 | 200 | 200 |
| `/manage/finances/` | 403 | 403 | 200 |

The manager's 302 on accounting section redirects is followed by a 403 in the workspace; the bills
redirect resolves to the manager-permitted vendor-bills section. The matrix treats those as effective
Admin+ except vendor bills.

## What the code establishes

- Manager and owner share every operational screen and its data. The manager is not a reduced read-only
  owner; the owner is not a separate operational UI.
- The differences are concentrated in two areas:
  1. **Company-private accounting/ownership** — accounting workspace, journals, statements, equity,
     closing, bank reconciliation/statements, exports, financial start, ownership.
  2. **Administrative/destructive controls** — deletes, document/attachment removal, role changes and
     site administration.
- The owner/operations workspace fork, `Finances` page, switch and landing preference are **presentation
  additions**, not a meaningful role capability difference. They are the main source of the complexity
  the owner is reacting to.
- `ADMIN` is a real delegation role: it shares the Admin+ finance/administration gates with the owner but
  does not get the owner-only Finances page, workspace switch or role changes.
- Site administration is gated by Django's `is_staff`, not by the RHP role alone.

## Core distinctions to preserve

1. **Admin+ company-private finance, ownership and reporting.**
2. **Admin+ destructive/account administration**, with role changes remaining SUPERADMIN-only.

Everything else should be shared staff UX. The current owner/operations fork does not correspond to a
server-side capability difference and can be retired.
