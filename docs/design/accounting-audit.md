# Accounting audit — functions, navigation and language

**Date:** December 2, 2026 · **Decision:** [ADR-039](../decisions/ADR-039-accounting-workspace-and-reports.md)
· **Record:** [E20](../extensions/E20-accounting-home.md)

## Why the audit

The accounting area was built screen by screen. Each screen was reasonable on its own, but the set no
longer read as one workspace: a tab strip appeared only on the overview, the word *Reports* meant two
different destinations, and the books exposed their internal keys. This document inventories what exists,
answers the three questions the owner raised, and records the refocus decisions.

## Inventory

| Section | Function | Reader | Data | Finding |
| --- | --- | --- | --- | --- |
| Overview | Counts, trial balance, AR state, task list | Manager+ | `trial_balance`, `ar_control_tie`, `unposted_count` | Tab strip only here; AR duplicated; CLI instruction |
| Journals + detail | Immutable journal list and one entry | Manager+ | `JournalEntry`, lines | Raw `source_key` as title and search hint |
| Chart | Accounts, flags, mappings | Manager+ | `ChartAccount` + `AccountMapping` | Raw `event_key` in the mappings column |
| Controls | AR comparison numbers | Manager+ | `ar_control_tie` | No pending list, no action, thin explanation |
| Opening balances | Starting batches | Manager+ | `OpeningBalanceBatch` | Journal link prints `source_key` |
| Vendor bills | Bills, detail, create | Manager+ | `VendorBill` | Intro describes a feature B3 already shipped |
| Bank accounts | Accounts, statements, reconciliation, OFX | Manager+ | `BankAccount`, statements | Fine |
| Reports (accounting hub) | Seven financial statements | Manager+ | report views | Duplicates the Phase 10 Reports hub |
| Exports | Checksummed journal CSV/plain text | Manager+ | `ExportBatch` | Function is distinct; the name reads like Reports |
| Owner | Contributions and draws | Manager+ | `OwnerTransaction` | E19 confidentiality boundary still open |
| Close | One closing journal | Manager+ | closing form | Fine |

Reachability: only `/manage/accounting/` rendered the tab strip; every other section rendered a standalone
page with an "Accounting" eyebrow and no strip. Detail and form pages are drill-downs, not sections.

## The three questions

**1. Is Reports a main navigation item or an Accounting subitem? — Main.**

Only three of the thirteen reports are accounting statements. The Phase 10 set (rent roll, balances due,
payment history, lease expirations, maintenance aging, occupancy) answers portfolio and operations
questions; filing those under Accounting would misgroup them, and the E9/E18 navigation rule is grouping by
job. The accounting hub is retired; its seven statements become a *Financial statements* group in the one
hub. Industry products likewise keep a reporting destination separate from the chart/journal workspace —
see [Rentari's accounting menu](https://www.rentari.ai/help/guide-accounting-navigation#main-content) and
[PropertyBoss's accounting navigator](https://support.propertyboss.com/support/solutions/articles/44002823233-accounting-financials-guide).

**2. How should the tab strip behave? — It should switch the tile, not leave the workspace.**

The strip is a section switcher. The canonical URL becomes `/manage/accounting/?section=<name>` so every
section renders the same header and strip; the section below the strip is the only thing that changes.
Old URLs redirect and keep their query strings. Drill-downs (one journal, one bill, one bank statement) and
forms keep their own URLs and show the shell with the parent tab marked, because they are not sections.
The previous deferral is closed: [layout-primitives.md](layout-primitives.md) now records the pattern.

**3. What is the AR control? — A reconciliation check, not an admin area.**

It compares two views of one number: the general-ledger control (account 1200 Tenant AR, net of 2400 Tenant
credits held) and the tenant sub-ledger built from charges, receipts and applications. They are supposed to
match exactly; a difference means a source event is missing, duplicated or posted outside the normal path
([control accounts](https://www.thebalancemoney.com/what-is-a-control-account-5219370),
[AR subledger to GL control](https://loopfour.ai/articles/how-do-i-reconcile-the-ar-subledger-to-the-gl-control-account)).
It is Manager-visible because all accounting is manager-only — there is no superadmin section. The warning is
about **pending source events** (repairable by posting them) and **differences** (never repaired by editing
AR; find the event). The card told the reader to run `manage.py accounting_sync` because no screen existed
for the repairable half; E20 adds that action, audited and idempotent.

## Decisions

| # | Decision |
| --- | --- |
| D1 | Reports is a main navigation item; one hub with *Operations* and *Financial statements*; accounting hub/tab/button removed; report URLs and CSVs unchanged. |
| D2 | Accounting is one workspace at `?section=` with ten sections; old URLs 302 preserving query; detail/form pages keep URLs with the shell and parent tab. |
| D3 | Book checks replaces Controls: trial balance, tenant-accounts comparison, pending breakdown; Admin+ may post pending entries (dry run then confirm), audited; differences stay visible. |
| D4 | Plain labels for journal sources/events and account mappings; raw keys behind a *Technical details* disclosure; corrected copy. |
| D5 | E19 unchanged: Owner money stays Manager-visible until the ownership questions are answered. |

## Follow-ups

- **E19** decides whether ownership surfaces become Admin+ only; Owner money is untouched here.
- The owner's ChatGPT industry study, when supplied, is linked next to the references above.
- The Reports hub stops at the seven statements; accountant exports deliberately remain in Accounting
  because they are a batch export with checksums, not a report.

## Post-review verification

An independent review of this workspace and the E20 plan was checked against the code:

- **Trial balance.** Confirmed: the table summed gross debit and credit activity per account. Net ending
  balances (the conventional presentation) are $35,225 on each side for the dev data. The report now shows
  net balances, with gross activity behind a labelled disclosure.
- **The pending entry.** Confirmed and explained: the visible unposted event was a credit application that
  the posting service intentionally skips because the receipt is already in receivables. Pending events are
  now classified by cause, and "not posted by design" is not an error.
- **AR aging versus the GL.** Not reproducible on current data; the earlier figures were different scopes.
  The sub-ledger and the GL reconcile exactly at the same date (open + scheduled − unapplied − held credits),
  and a same-scope test now covers it.
- **Posting can resolve a difference.** Accepted. A missing charge is the difference; posting it clears it.
  The invariant is that no unsupported balancing entry may be created.
- **Closed periods.** There was no closed-period concept beyond the closing journal. The policy is now:
  nothing on or before the latest close is posted automatically; those events are listed for an explicit
  decision. Reopening a period is out of scope.
- **Scope.** Accounting is global (single owner-operator); per-property pending scope is recorded, not built.

The review's "five primary tabs plus Tools" structure, its accounting vocabulary and its operator-first
Overview are adopted; NNN-recoverable vendor bills and a separate business-transaction view are deferred.
