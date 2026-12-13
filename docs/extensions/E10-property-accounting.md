# E10 — RHP property accounting

**Status:** Building
**Kind:** Additive — landlord-side accounting for properties Robert Hunter Properties owns
**Register:** `docs/extensions.md` §11
**Blueprint:** [property accounting](../design/property-accounting.md)
**B1 contract:** [B1 readiness](../design/b1-readiness.md) · [ADR-032](../decisions/ADR-032-b1-readiness.md)
**NNN direction:** [E23](E23-business-operations-and-nnn.md) · [ADR-045](../decisions/ADR-045-annual-nnn.md)
**Decisions:** [ADR-026](../decisions/ADR-026-property-accounting.md) · [ADR-027](../decisions/ADR-027-simple-cutover.md) · [ADR-028](../decisions/ADR-028-one-kernel.md) · [ADR-029](../decisions/ADR-029-lease-future-and-people.md) · [ADR-030](../decisions/ADR-030-people-and-portal-logins.md) · [ADR-031](../decisions/ADR-031-move-out-settlement.md)

## Open questions for the owner

**How to answer:** reply on this work item, comment on the linked ticket, or say it in the session. This
description is generated from `docs/extensions/E10-property-accounting.md`, so an edit typed here is
overwritten by the next sync — your reply is what fills the **Your answer** column.

| # | Question | Detail | My recommendation | Your answer |
| --- | --- | --- | --- | --- |
| E10-Q1 | What are the fiscal year, the filing entity and the tax basis? | RHPDEV-128 | Calendar year, with accrual journals and cash-basis reports as a view (the blueprint default). Confirm with your accountant. | Calendar year, accrual journals with cash-basis reports as a view — recommended accepted. Filing entity not yet named. |
| E10-Q2 | Where do the opening balances come from, and on what date do the books start? | RHPDEV-129 | Start on the cutover date with manager-stated balances and notes (ADR-027); use your accountant's trial balance if one exists. | The cutover date is the start; balances are manager-stated with notes — recommended accepted. |
| E10-Q3 | Do security deposits sit in a separate account, and what is the statutory return deadline? | RHPDEV-131 | The model supports separation either way. Tell me the account practice and the deadline your state applies, and RHP will enforce the date. | Deposits sit in the same account. ORS 90.300 — return within 31 days. |
| E10-Q4 | Which bank accounts should be registered, and CSV first or OFX/provider feed? | RHPDEV-133 | Register the operating and deposit accounts, start with CSV import (built and tested), add OFX once the accounts are known. | Columbia Bank — one checking account today; a deposit account and a savings account are planned. |
| E10-Q5 | Will your accountant/CPA review the setup, and which Schedule E lines should the chart map to? | RHPDEV-130 | A one-off CPA review of the chart, the opening journal and the Schedule E mapping — before B4 is treated as signed off. | No CPA review needed. |
| E10-Q6 | Should E6 (post-tenancy charges with evidence) be built next, so a withheld deposit can post? | — | Yes. Retained damages or cleaning cannot post until E6 exists (ADR-032 §9), and E6 also closes a Proposed extension. | Yes — build E6 next. |
| E10-Q7 | What gets built next: E6, manual bank matching and OFX, the accounting vocabulary walk, or Phase 10 reporting? | — | E6 first, then manual matching and OFX, then the vocabulary walk as Robert; Phase 10 after go-live onboarding. | Recommended accepted: E6, then manual matching and OFX, then the vocabulary walk; Phase 10 after onboarding. |

## What this is

RHP keeps the tenant sub-ledger it already has and adds a real double-entry general ledger that posts
from it, reconciles the bank against it, and prints the statements — the way the property-management
products that do this for a living do it — then exports a journal for an accountant rather than
outsourcing the books to one ([ADR-026](../decisions/ADR-026-property-accounting.md)).

The sub-ledger answers *"what does this tenancy owe?"*. The GL answers *"what did the property earn and
spend, what is in the bank, and what is the owner's position?"*. Both are needed, and the sub-ledger stays
authoritative for its own question.

## Decisions that govern it

| Decision | What it settled |
| --- | --- |
| ADR-026 | Accounting is built in, not outsourced; QuickBooks is a one-way export. Applies only to properties RHP owns. |
| ADR-027 | Simple cutover: a manager states debt, credit or zero with a note and optional evidence. No history reconstruction, no CSV import engine, no "verified history" claim. |
| ADR-028 | One kernel: append-only sub-ledger, one charge write path, persisted applications, deposits as a held liability, the vocabulary in [kernel](../kernel/events.md). |
| ADR-029 | A signed tenancy whose term has not begun is `FUTURE` — scheduled, posting nothing. |
| ADR-030 | A lease party is a person; a portal login is an optional link on that person. |
| ADR-031 | Move-out settlement: the deposit applied, the whole account stated. |
| ADR-032 | B1 contract: numbered chart, unique `<model>:<pk>:<transition>` journal identity (balanced, immutable, same transaction, replay-safe), AR control ties to the subledger exactly, no manual journal to a control account, retained deposits by charge-then-apply. |

## What exists in the code today

`apps/accounting` — roughly 3,150 lines, 6 migrations, 15 models, 58 tests across 11 files:

- **B1** — chart of accounts and mappings; immutable sourced journals with posting hooks for charges,
  adjustments, payments and opening credits; AR-control and trial-balance services;
  `accounting_sync` and `accounting_status` commands; reviewed opening-balance batches.
- **B2** — vendor bills and payments with AP control; deposit movements (received and returned —
  retention waits on E6).
- **B3** — bank-account registry, CSV **and OFX** statement import, exact auto-matching, manual
  matching (match or unmatch before reconciliation, audited) and reconciliation.
- **B4** — income statement, balance sheet, cash flow, Schedule E summary, AR/AP aging and deposit
  register, each with a CSV download. AR aging has Summary and Detail views, filters, an **Unknown
  age** column, and as-of reconstruction that proves against the AR control (ADR-037).
- **B5** — closing, owner transactions, and checksummed accountant exports (journal CSV and plain-text
  journal).

The area is reachable at `/manage/accounting/` and appears in the staff navigation under **Money** for
managers (`apps/common/context_processors.py`). Every view is manager-gated; nothing here is tenant-facing.

## What is open

1. **Go-live onboarding — answered.** The five facts in the table above are settled: calendar year with
   accrual journals and cash-basis views, a cutover start date with manager-stated balances, deposits in
   the same account under ORS 90.300's 31-day return, Columbia Bank as the single operating account with
   a deposit and a savings account planned, and no CPA review. Still to collect before go-live: the
   filing entity, the real opening figures and the account numbers.
2. **Bank matching and feeds.** CSV and OFX import, exact auto-matching, manual matching and
   reconciliation all exist. A direct **provider feed or aggregator** does not — deliberately, until an
   institution is chosen; the statement import is the bridge until then.
3. **Retained deposits.** **E6** (post-tenancy charges with evidence) is built in development on
   `rhp-e6-post-tenancy`, so a withheld damage or cleaning portion can now be raised as a charge and the
   deposit applied against it (ADR-032 §9). It waits on owner review, not on code.
4. **Schedule E mapping.** No external review will happen (E10-Q5). The blueprint's default mapping stands
   and can be adjusted in the editable chart if an accountant later disagrees.
5. **Production initialization.** Requires separate, explicit owner confirmation — target database,
   media directory, launch date and downtime, a verified backup, no demo or synthetic records, the real
   portfolio and stated balances, and accounting unavailable until openings and reconciliation are
   approved ([cutover initialization](../workflows/cutover-initialization.md)).
6. **Superseded proposals.** Full-history migration and the prior-lease activity calculator were
   superseded for the initial cutover. They are history, not pending work.
7. **The vocabulary walk is done** — see *Close-out* below. Three jargon renames remain as follow-ups.
8. **The Plane description was stale.** RHPDEV-124 carried a stub that predated B1–B5; this record
   replaces it.

## Close-out — the vocabulary walk

The accounting screens were walked against the [approved financial vocabulary](../design/financial-vocabulary.md)
and the owner's own audit note (*"getting lost on the technical jargon"*). What the walk found:

| Where | Before | Now |
| --- | --- | --- |
| AR detail bucket | `unknown (unknown)`, `current` lower-case | **Unknown** once; **Current** capitalised |
| AR report description | "Open tenant charges by age" | Explains the as-of reconstruction, the Unknown column and the AR reconciliation |
| Report titles | "AR aging", "AP aging" | **Kept** — the owner's own industry review uses these terms, and plain-language descriptions sit under them |
| "Control", "Journals", "Opening balances", "Trial balance" | Jargon headings | Recorded as three plain-language renames; each changes navigation, so they are a separate pass with the owner, not guessed at here |

Also closed in this pass: the AR aging figure/reconciliation behaviour (ADR-037), the B3 manual matching
and OFX import, and the E10-Q3 deadline fact (ORS 90.300 — 31 days) recorded against E5.

## Deliberately not built

Trust/escrow accounting and management fees (RHP owns its properties); third-party owner distributions;
1099 e-filing; depreciation and tax schedules (a separate owner-facing domain, `docs/extensions.md` §13);
payment processing (Phase 11); bank aggregators; multi-currency; and anything tenant-facing — the GL never
appears in the tenant portal.

## Known gaps and defects

- No manual bank matching and no OFX/feed adapter (item 2 above).
- Retained-deposit posting blocked on E6 (item 3).
- Schedule E mapping rests on the blueprint default; no external review (item 4).
- Accounting is a development capability: it has never run against the real books, and go-live is a
  separate, explicitly confirmed initialization (item 5).
- The screens have not been reviewed against the owner's plain-language vocabulary (item 7).
- AR aging names the primary tenant; there is no business/company name field on a person or lease yet,
  so a commercial tenant's trading name has nowhere to live (a possible follow-up extension).
- The statutory deposit deadline is known — **ORS 90.300, 31 days** — but is not yet enforced on the
  move-out statement; that needs a move-out date on the statement and is an E5 follow-up.

## Recommended next order

1. Review **E6** (post-tenancy charges with their evidence) on real move-out data — built in development,
   and it unblocks retained deposits.
2. Add manual bank matching, then the **OFX** adapter on top of the existing CSV import.
3. Finish the plain-language renames the vocabulary walk recorded (control, journals, opening balances).
4. Rehearse production initialization separately and confirm it in writing.
5. Before go-live: the filing entity, the real opening balances and the Columbia Bank account numbers.

## How to verify it

- `make -C ecosystem verify` — the plan, this record and the published copies agree.
- The RHPDEV-124 description equals this record.
- Walk `/manage/accounting/`: chart, a journal, the AR control tie-out, a vendor bill, a bank statement
  import and reconciliation, one report exported to CSV, and the closing screen.
- In the checkout: `make test`, `make lint`, `make check`, `make check-deploy`.
