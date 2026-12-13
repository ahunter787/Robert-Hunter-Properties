# E19 — Ownership records and financial visibility

**Status:** Building — Q7 answered 2026-12-12 and the finance boundary implemented; E19-A ownership records still to build. **Superseded in part by [E23](E23-business-operations-and-nnn.md)/[ADR-044](../decisions/ADR-044-shared-team-and-purpose-workspaces.md):** Robert and Austin now share staff capabilities and Business records; the owner/manager privacy split no longer applies between them.
**Kind:** Core-semantic — ownership becomes data, and a financial confidentiality boundary is enforced
**Register:** `docs/extensions.md` §14
**Study:** [Owner vs. Manager — industry standards](https://chatgpt.com/share/6b109271-ae80-83e9-acf1-84408736b68e) — six platforms (Innago, Buildium, AppFolio, Yardi Breeze, DoorLoop, Rentec Direct) plus OWASP authorization guidance
**Related:** [ADR-003](../decisions/ADR-003-role-on-user-model.md) (role model) · [ADR-030](../decisions/ADR-030-people-and-portal-logins.md) (people, optional logins) · [E10](E10-property-accounting.md) · [`security.md`](../security.md)

## Open questions for the owner

**How to answer:** reply on this work item, comment on a linked ticket, or say it in the session. This
description is generated from `docs/extensions/E19-ownership-records-and-financial-visibility.md`, so an
edit typed here is overwritten by the next sync — your reply is what fills the **Your answer** column.

| # | Question | Detail | My recommendation | Your answer |
| --- | --- | --- | --- | --- |
| E19-Q1 | Is RHP staying an owner-operator (Model A), or is managing for external owners (Model B) a realistic path? | study §2–3 | Stay Model A — Robert owns the business and the buildings. Record ownership data anyway so B stays open. | **Recommended — yes, recommends Model A** |
| E19-Q2 | Should Robert keep the superadmin management login, or have a separate restricted "owner" view? | study §1 | Keep superadmin: he sees the whole business and administers it. A restricted owner view is for external owners. | **Recommended — keep superadmin** |
| E19-Q3 | Which finances count as "company-private" for a Manager? | study §6 | Equity, owner draws and contributions, closing, financial statements, Schedule E and exports — private. Rent, bills, maintenance costs — operating. | **Unsure, for now recommended** — provisional |
| E19-Q4 | With one shared checking account, may a Manager reconcile the bank or export statements? | study §5 | No, until accounts are separated or draws are isolated. A hiding rule on a screen is not confidentiality. | **Recommended — no manager bank reconciliation or statement exports while the account is shared** |
| E19-Q5 | One owning entity for all five buildings, or per-building ownership (different LLCs, partners, shares)? | study §1 | Record the owning party per building; add shares only when more than one party holds a building. | **At the moment there is only one owning entity** |
| E19-Q6 | When, if ever, should an Owner portal exist? | study §3 | Only when external owners exist (Model B). Not now — and an accountant login stays out of scope until you ask for it. | **Recommended — no plans for external owners at this time** |
| E19-Q7 | Should managers keep read access to journals, or receive only scoped operating reports and CSVs? | UX review, December 2026 | **No journal read for managers.** They get permitted operating reports and CSVs; journals, reconciliation, statements and exports stay with authorized administrators. This supersedes the earlier "journals: read" line in the provisional matrix. | **Managers view authorized operating records, run scoped reports and export the same data as CSV — tenant balances, recorded payments, vendor bills, maintenance costs and recoveries, with links to the underlying records. Journals, journal exports, company statements, shared-bank statements and reconciliation are administrator-only. Apply the same scope to totals, drill-downs, direct links and exports.** |

## Owner answers (2026-12-11)

The owner answered on the Plane work item; the answers are folded here because the published description
is generated from this record (ADR-018).

- **Q1 — Model A confirmed.** Robert owns the business and the buildings. Ownership is still recorded as
  data so Model B remains open, but no external-owner work is planned.
- **Q2 — Robert keeps the superadmin management login.** No separate restricted owner view is built while
  he is the only owner-operator.
- **Q3 — provisional.** The recommended boundary is adopted **for now** — equity, draws, closing,
  statements, Schedule E and exports are company-private; rent, bills and maintenance costs stay
  operating — but the owner is unsure and it will be revisited. Any E19-B implementation must record the
  boundary as provisional, not settled.
- **Q4 — firm.** A Manager may not reconcile the bank or export bank statements while RHP uses one shared
  checking account. This is the study's strongest warning and remains the reason a menu-level hide is not
  enough.
- **Q5 — one owning entity.** There is one owner for all five buildings today. Ownership records will
  point every property at that same party; shares, multiple LLCs and different partners are deferred.
- **Q6 — no Owner portal, no Accountant role.** External owners are not planned; the accountant stays a
  human the office sends exports to, not a login.

**What this unblocks:** E19-A (ownership records, no access change) can start now. E19-B (the
confidentiality boundary) can be built on the firm Q4 answer and the provisional Q3 matrix, but is not
"released" until Q3 is firmed. E19-C (separating the shared account) remains a business decision before
any manager gets bank access. E19-D stays deferred.

## Finance boundary implemented (2026-12-12)

Q7 is answered. Managers keep the vendor-bill and operating-report surfaces; the accounting workspace,
journals, chart, controls, company statements, bank statements/reconciliation, closing, owner equity and
accountant exports are Admin+. The manager Expenses & Recoveries page links vendor bills and AP aging.
Reports are filtered by role before rendering, and direct URLs/exports enforce the same scope. E19-A
(ownership records) remains the next slice.

## December 2026 UX reconciliation

The UX review separated three financial jobs: **Rent & Payments** (operations and each tenant's own
tenancy), **operating finance and Reports** (managers; vendor bills, costs, recoveries, permitted reports
and scoped CSVs) and **company accounting** (authorized administrators; journals, bank reconciliation and
statements, company statements, owner equity, closing, accountant exports). Shared checking reconciliation
and statement exports stay with administrators, consistent with Q4.

That direction conflicts with the earlier **journals: read** line in the provisional matrix. Rather than
silently changing access, **Q7** asks the owner to confirm the removal. Until it is answered, E19-B is not
released. Q3 remains provisional; E19-A (ownership records) is unaffected.

## What this is

Whether RHP needs a sixth **Owner** account role was raised while collecting E10's go-live facts. The
study that answers it says the industry separates three identities that RHP currently has no words for:
the **business owner** who controls the company, the **property owner** who owns the real estate, and the
**property manager** who operates it. They can be three parties, or — as at RHP today — one.

## What the study found

- **RHP is an owner-operator (Model A).** Robert owns the business, the five buildings and runs them. An
  "owner portal" in this industry exists for **third-party management** (Model B): it gives external owners
  visibility of their properties without administrative control of the management company.
- **Do not add Owner as a sixth role now.** Rentec Direct states that a private landlord "is the owner and
  manager"; DoorLoop keeps **ownership records separate from management roles** — an owner can exist with
  no login, is never given a management role, and is invited to a portal only when a portal exists.
- **The sharpest technical finding:** RHP uses **one shared checking account**. Hiding an "Owner
  Transactions" page does not make draws confidential, because the ledger, bank statements, the
  reconciliation screen, exports and aggregate reports all reveal them. Confidentiality must be designed
  into the data and the surfaces, not the menu.
- **RBAC is adequate now**, but loses expressiveness as accountants, investors, ownership relationships and
  property assignments appear.
- **Robert should use the management portal** with full visibility; restricting the principal to a
  read-only owner role would misrepresent his position. A future manager "should be able to run those
  properties without being granted unrestricted access to the company's private financial affairs".

The study's own limits, recorded: public vendor documentation only (no authenticated testing), and it
assumes RHP is the legal owner of all five buildings — title and filing entity still need confirming.

## What the code does today

- **Five roles** — `SUPERADMIN`, `ADMIN`, `MANAGER`, `MAINTENANCE`, `TENANT` — one `role` field on
  `accounts.User` gates the portal ([ADR-003](../decisions/ADR-003-role-on-user-model.md)).
- **Managers see the whole money area**, including equity, owner draws, closing, statements and exports:
  95 `ManagerRequiredMixin` occurrences and 86 `is_manager_or_above` checks. [`security.md`](../security.md)
  states accounting is manager-only.
- **No ownership data exists.** `Property` has no owner field; `contacts.Person` is a tenant/lease contact
  (ADR-030 made people master data with an optional login).
- **Owner money already exists in the books**: `OwnerTransaction` (contribution/draw), equity accounts
  3000/3070/3100, and owner-level journal lines with no property dimension.
- [`extensions.md`](../extensions.md) §13 already anticipates an owner-facing business domain (taxes,
  depreciation) that "must be server-side owner/staff-only" — a rule that does not exist yet.

## Recommendation (adopted 2026-12-11)

Adopt the study's position rather than a sixth role:

1. **Keep five roles.** Robert stays `SUPERADMIN` in the management portal.
2. **Ownership is data.** An **ownership record** per property names the owning party — person *or* entity —
   with optional share and start/end dates. It needs **no portal login**, exactly the DoorLoop split and
   the shape of ADR-030. Admin-managed; no access changes in the first slice. The owner has one entity
   today, so every property points at the same party and shares stay empty.
3. **Draw a financial confidentiality boundary.** Classify surfaces as *operating* (rent ledger, charges
   and payments, vendor bills, maintenance costs) and *ownership* (equity, contributions and draws,
   closing, financial statements, Schedule E, exports, bank statements and reconciliation). Ownership
   surfaces are admin/superadmin only; managers keep operating finances.
4. **Record the shared-account caveat as a decision, not an oversight.** Until the checking account is
   separated or draws are isolated, bank statements, reconciliation and statement exports stay with
   admin/superadmin. This is the study's strongest warning and the reason a screen-level rule would fail.
5. **Defer, do not reject**: an Owner portal (Model B), the **Accountant role** (you said not yet), owner
   statements and distributions. Each gets its own decision when an external owner or a bookkeeper exists.

## Confidentiality matrix (adopted provisionally — Q3)

| Surface | Manager | Admin / Superadmin |
| --- | --- | --- |
| Portfolio, leases, tenants, rent ledger, charges and payments | full operations | full |
| Vendor bills / AP, maintenance costs | full operations | full |
| Journals | read | full |
| Bank statements, reconciliation, statement exports | **no** while the account is shared | full |
| Equity, owner draws and contributions, closing | **no** | full |
| Income statement, balance sheet, cash flow, Schedule E, exports | **no** | full |
| Ownership records, chart, mappings, opening balances, roles | **no** | admin |

## Slices

- **E19-A — ready to build.** Ownership records: model, admin screen, migration, tests. The owner has one
  entity, so records default to it and shares are not asked for. No access change.
- **E19-B — provisional.** The confidentiality boundary on the surfaces above; `security.md` matrix;
  role tests including denied cases. Firm on Q4 (no manager bank reconciliation/exports), provisional on
  Q3 (statements, Schedule E, equity). It ships marked provisional until Q3 is confirmed.
- **E19-C** — the shared-account question: separate accounts, or isolate draws so reconciliation can be
  delegated; decide before any manager gets bank access.
- **E19-D (later)** — Owner portal for external owners, accountant access, owner statements.

Each slice needs its own approval, migration, tests and the full gate.

## Deliberately not built

A sixth `OWNER` role; an owner portal; the Accountant role; owner statements and distributions; 1099s;
depreciation and tax schedules (§13); any write access for external parties; and any change to tenant
privacy — an external owner will see property-level totals, never tenant personal data.

## Known gaps

- Managers can currently see ownership finances; this record does not change code.
- The single checking account means data-level isolation is unresolved until E19-C.
- Ownership records do not exist, so per-property ownership reporting and any future portal have no basis
  until E19-A.

## How to verify it

- `make -C ecosystem verify` — the plan, this record and the published copies agree.
- The RHPDEV E19 work item's description equals this record.
- When implemented: denied-and-allowed tests per role for every ownership surface, plus the
  `security.md` matrix updated in the same change.
