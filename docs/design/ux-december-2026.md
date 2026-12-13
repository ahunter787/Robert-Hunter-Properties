# UX review — December 2026

**Status:** Implemented for E21-A, Money, Maintenance, Tenant and Reports; the Properties/Units workspace was rolled back at the owner's request. Owner walkthrough remains the release gate
**Sources:** the Outline *Design* collection (UX, UX decisions and discussion, Workspaces and navigation,
Move-out and expense recovery pilots, Finance, banking and access, Phase 11 design inputs and AutoPay, the
workflow pilot report, and the sample screens), plus the shared [workflow study](https://chatgpt.com/share/6b1d1c85-ed7c-83e9-8d84-887bafbd027b)
and the [initial study](https://chatgpt.com/share/6b1c40be-8584-83ea-9e73-3fc81c44bb16)
**Decisions:** [ADR-041](../decisions/ADR-041-owner-and-operations-workspaces.md) · [ADR-042](../decisions/ADR-042-records-in-context.md)
**Records:** [E21](../extensions/E21-workflow-pilots-and-return-path.md) · [E22](../extensions/E22-owner-and-operations-workspaces.md) · [E19](../extensions/E19-ownership-records-and-financial-visibility.md) · [E6](../extensions/E6-post-tenancy-charges.md) · [Phase 11](../phases/phase-11-payment-integration.md) · [ADR-040](../decisions/ADR-040-move-out-workspace.md)

This page carries the decisions out of the editable Outline work and into the repository. It does not
change code, permissions or the phase schedule.

## The experience contract

One Django application, one authoritative data model and the existing domain services. Each person gets a
starting point matched to their work; the same record is reachable from portfolio lists, search and related
screens with its context preserved.

| Experience | Home and purpose | Direction |
| --- | --- | --- |
| Business overview | Robert's default: business health, decisions, important developments | Needs attention leads; five-building summary beneath. A labeled switch opens the same Operations workspace Austin uses, on Robert's existing account. Cash figures separate usable money from deposits held for tenants. |
| Operations | Austin and staff: find and finish daily work | Today, Properties, Tenancies, Rent & Payments, Maintenance, Inbox. Reports and search stay global utilities. One operating-finance entry (vendor bills, costs, recoveries); final label after the pilot. |
| Tenant portal | Phone-first rent, lease, repairs, documents, messages | Current/upcoming/overdue/pending/returned states; statement and payment instructions until Phase 11. Cover former, upcoming and multiple tenancies. |
| Assigned work | Maintenance staff | Assigned jobs only, with location, context and permitted attachments; existing scopes. |
| Site administration | Authorized account and system work | Separate from daily operations; existing admin paths where they meet the task. |
| Accountant | External professional | Receives approved exports under E19; no login. |

The Business overview is a **presentation** on the existing SUPERADMIN account. It creates no OWNER role and
does not replace server-side role and object checks.

## Attention and record layouts

Three labels, derived from existing records — no approval model until a real approval requirement is agreed:

- **Decision needed** — Robert's input or approval is required.
- **For awareness** — a significant event Austin is handling.
- **Routine** — Austin handles it in Operations; it stays on the work order and building record.

The exact inclusion rules are an open owner question (E21-Q1). Every work item links to a concrete record
and action, preserves filters, and provides a clear return path. Record pages keep a persistent heading,
state, local sections and one primary action; disclosures stay local and addressable sections get links.

## Workflow standard

Two real workflows establish the navigation standard before any workspace redesign:

1. **Move-out** (E6): both the tenancy and the rent ledger reach the same Move-out home. Follow-up work is
   the route/action map, return context through deposit save, credit application, evidence upload, cancel
   and error states, eligibility for applying a retained deposit, and retiring confirmed duplicates.
2. **Commercial expense recovery** (E2/E10): the property and the recoveries desk reach the same bill,
   allocation and posted charge, and the tenant's statement explains their own share. This verifies existing
   behaviour; a new recovery report is a separate scope decision.

The merge criterion: every supported action has a canonical screen, every old entry point has an explicit
outcome, and every superseded implementation is removed or has a documented reason to stay.

## Finance access

Three kinds of financial work:

| Surface | Who | Work |
| --- | --- | --- |
| Rent & Payments | Operations staff; each tenant for their own tenancy | Charges, payments, balances, statements, deposit and closeout as permitted |
| Operating finance and Reports | Managers and authorized administrators | Vendor bills, operating costs, expense recoveries, operational reports and scoped CSVs |
| Company accounting | Authorized administrators | Journals, bank reconciliation and statements, financial statements, owner equity, closing, accountant exports |

Shared checking reconciliation and statement exports stay with administrators. This reconciles with E19's
provisional journal-read proposal by **opening a question (E19-Q7)** rather than silently changing access.
Financial scope is applied server-side before totals or exports; menus complement checks.

Banking design assumes one shared operating account today and separate tenant-deposit and reserve accounts
later. Label book versus statement figures; internal transfers are neither rent income nor operating cost.

## Phase 11 inputs

Phase 11 remains the home for live payments. The design contributes:

- phone-first bank linking, one-time ACH and optional AutoPay in Rent & Payments;
- two AutoPay modes — unpaid eligible base rent, or the unpaid eligible current invoice;
- separate authorization before adding older balances; pre-debit date, amount, eligible lines, exclusions,
  projected allocation and remaining balance;
- allocation is distinct from withdrawal: covered Oregon residential tenancies follow ORS 90.220(9); the
  commercial rule needs its own decision;
- provider, fees, notices/consent mechanics, returns and rollout remain open (P11-Q5…Q9).

No live integration is authorized by this review.

## What this does not do

No permission, schema or navigation change; no new role; no production data or payment processor; the
prototype's fictional numbers and hard-coded settle/allocation scenarios are review evidence only. The
existing ledger, accounting and settlement services remain authoritative.
