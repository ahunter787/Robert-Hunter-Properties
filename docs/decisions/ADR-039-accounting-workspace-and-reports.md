# ADR-039: The accounting workspace and one Reports destination

- **Status:** Accepted — owner approved the refocus plan
- **Date:** 2026-12-02
- **Extension:** E20, branch `rhp-e20-accounting-home`
- **Depends on:** ADR-032 (the accounting kernel), ADR-037 (AR aging), ADR-038 (reporting and search)

## Context

The accounting area grew one screen at a time. Its overview carried a tab strip that only the overview
showed, so every tab click landed on a page that no longer looked like the workspace. The strip also
contained **Reports**, while the left navigation gained its own **Reports** item in Phase 10 — the same
word for two different hubs. The journals and chart printed kernel identifiers (`charge:20:created`,
`charge.POST_TENANCY.UNPAID_RENT`) with no user-facing translation, and the AR-control card told the
owner to run `manage.py accounting_sync` because no screen offered the action.

## Decision

1. **Reports is a main navigation item.** One hub with two groups: *Operations* (rent roll, balances due,
   payment history, lease expirations, maintenance aging, occupancy) and *Financial statements* (income
   statement, balance sheet, cash flow, Schedule E, AR aging, AP aging, deposit register). The accounting
   hub, its tab and its header button are removed; `accounting:report-index` permanently redirects to the
   hub. Report URLs and CSV endpoints do not change.
2. **Accounting is one workspace with sections.** Canonical URL `/manage/accounting/?section=<name>`:
   Overview, Journal, Accounts, Book checks, Starting balances, Vendor bills, Banking, Accountant exports,
   Owner money, Period close. Old section URLs redirect (302) preserving the query string. Drill-downs and
   forms keep their own URLs and show the same shell with the parent tab active.
3. **Book checks replaces Controls.** It shows the trial-balance balance, the tenant-accounts comparison
   (GL 1200 net of 2400 against the sub-ledger), and the pending source events with a breakdown. Managers
   read it; **Admin and above** may post pending events, through the same idempotent service the command
   uses, audited as `ACCOUNTING_SYNC_RUN`. A difference is never adjusted: posting missing events can
   close a pending gap, not a genuine difference.
4. **Plain language, raw keys behind a disclosure.** Journal and mapping identifiers get human labels
   generated from the source key and a mapping-label table; the raw key stays available under a native
   `<details>` "Technical details". Opening-batch links show a date, not a source key. Stale copy (vendor
   bills mentioning a not-yet-built bank feature) is corrected.
5. **E19 stays untouched.** Owner money remains Manager-visible until the ownership/confidentiality
   questions are answered; the audit records this as E19's open boundary.

## Alternatives rejected

- **Reports as an Accounting subitem:** three of the reports are property/operations data, not accounting.
- **Keeping the tab strip and only adding it to every page:** the strip exists to switch one tile; making
  the reader reload into a different page is the defect being removed.
- **A JavaScript tab strip:** the portal is server-rendered; links and native disclosures keep it working
  without a new dependency.

## Consequences

- One new workspace view and section partials; old section routes become redirects.
- Two migrations: the audit action and account-mapping descriptions. No money arithmetic changes.
- New tests for section switching, redirects, labels, and the audited pending-events action.
- The live-UI primitives document records the pattern; the previous "later design task" note is closed.

## Revision — industry review amendments

An independent review (owner-commissioned, December 2026) agreed with the Reports decision and the
shared shell, and corrected four points that are now part of this decision:

1. **Six sections, not ten equal tabs.** Overview · Transactions · Vendor bills · Banking · Bookkeeping ·
   Tools. Tools holds Chart of accounts, Opening balances, Accountant exports and Owner equity. Every
   existing function stays reachable.
2. **The Overview is operator-first.** Money (bank book balances, tenant receivables, unpaid vendor bills,
   undeposited funds) and outstanding work (reconciliation, pending entries, bills due) replace the journal,
   account, unposted and AR-control counters; the trial balance moves to Reports.
3. **The trial balance is net.** `trial_balance()` now returns each account's ending balance on one side;
   the gross movement view is `ledger_activity()` and appears as a labelled disclosure on the report.
4. **Posting safeguards.** Pending events are classified (postable, not needed, waiting, blocked, failed);
   events dated on or before the latest closing journal are never auto-posted; posting is per-event atomic,
   catches duplicate keys, and may legitimately resolve a TENANT ledger difference — it must never invent
   balancing entries. The tenant reconciliation shows gross receivables and held credits separately.

Authorization is tightened with it: Admin+ creates opening balances, posts the close and sees Owner equity;
Manager keeps read access to Bookkeeping and every operational report. E19 remains the production
dependency for ownership/tax confidentiality.
