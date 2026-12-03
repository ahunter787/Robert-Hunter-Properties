# E20 —Accounting home refocus

**Status:** Building — plan approved by the owner
**Kind:** Presentation — navigation, language and the action the AR check was missing
**Register:** `docs/extensions.md` §15
**Decision:** [ADR-039](../decisions/ADR-039-accounting-workspace-and-reports.md)
**Audit:** [Accounting audit](../design/accounting-audit.md)
**Branch:** `rhp-e20-accounting-home` (stacked on `rhp-10` until Phase 10 merges)

## What was wrong

- The accounting tab strip was shown only on the overview, and each tab opened a bare page on which the
  strip had disappeared. The strip also contained **Reports**, duplicating the left-navigation Reports
  hub that Phase 10 introduced. The same word meant two different destinations.
- Journals, the chart and the opening batches printed kernel identifiers: `charge:20:created`,
  `charge.POST_TENANCY.UNPAID_RENT`, `batch.journal.source_key`.
- The AR-control card instructed the owner to run `manage.py accounting_sync`. No screen could perform the
  action, so the one repairable warning could not be repaired from the GUI.
- The overview repeated the AR-control figure in a KPI and in a card, and the vendor-bill list described a
  bank feature as "until B3 adds bank accounts" after B3 had shipped.

## What this does

1. **One Reports destination** — left navigation only. The hub carries *Operations* and *Financial
   statements*; accounting loses its Reports tab, header button and hub. `accounting:report-index`
   redirects permanently. Report pages and CSV downloads keep their URLs.
2. **One accounting workspace** — a persistent header and section strip at
   `/manage/accounting/?section=`. Six primary sections: **Overview, Transactions, Vendor bills, Banking,
   Bookkeeping, Tools**; Tools holds **Chart of accounts, Opening balances, Accountant exports, Owner
   equity**. Old section names and old URLs redirect with their query strings; drill-downs and forms keep
   their own URLs inside the same shell.
3. **Bookkeeping** — a three-line Tenant ledger reconciliation (gross receivable, held credits, net), the
   trial balance state, bank reconciliation state, classified pending entries and the period close.
   **Post pending entries** is Admin-only, audited and idempotent; closed-period events are blocked; the
   closing entry is posted by an administrator after the checklist.
4. **Plain language with accounting terms** — *Chart of accounts*, *Journal entries*, *Opening balances*,
   *Owner equity*, *Bank reconciliation*, *Bookkeeping*; human journal and mapping labels, raw identifiers
   behind a *Technical details* disclosure.
5. **E19 unchanged** — Owner money stays Manager-visible; the confidentiality boundary remains E19's open
   question and is recorded in the audit.

## Deliberately out of scope

Ownership roles and confidentiality (E19); new accounting functions (depreciation, 1099, lender packs);
moving accountant exports into Reports; tenant-area changes; any change to money arithmetic, posting
semantics or the audit model's meaning.

## Verification

Rendered-HTML tests for the shell and section switching, redirects preserving `?q=`/`?page=`, the audited
pending-events action (dry run writes nothing; a second post is a no-op; non-admin forbidden), human labels
absent of raw keys outside a disclosure, and the one Reports entry point. Browser inspection at 1440px and
390px, screenshots under `docs/design/artifacts/e20-accounting-review/`, then the full gate and the
ecosystem sync/verify.

## Revision — the industry review (December 2026)

The owner commissioned an independent review of the same page and of the E20 plan. The claims were
checked against this repository before being accepted:

| Claim | Result |
| --- | --- |
| The trial balance shows gross activity, not ending balances | **True.** `trial_balance()` sums every line. The net ending balances are $35,225 on each side in the dev data — the review's figures exactly. |
| A pending entry is shown with no explanation, and the sync cannot clear it | **True.** The visible "1 unposted event" is a credit application that `post_application()` intentionally never posts (a receipt-sourced credit is already in receivables). Counting it as pending made the warning permanent. |
| Posting pending entries cannot change the AR difference (E20's acceptance criterion) | **The review is right, E20 was wrong.** A missing rent charge is precisely the difference; posting it resolves it. The invariant is "no invented balancing entries", not "no change". |
| AR aging ($10,600) disagreed with the GL ($33,225) | **Not reproducible.** Different datasets. Current dev reconciles exactly: 23,425 open + 11,000 scheduled − 1,200 unapplied − 200 held credits = 33,025 net. A same-scope test now guards it. |
| Managers need a per-property pending scope | RHP is a single owner-operator; accounting has no property scoping. Recorded as an assumption, not implemented. |
| Vendor bills should flag NNN recoverability; a business-transaction view is wanted | Deferred — both add data semantics or a second view; recorded as E10 follow-ups. |

Amendments adopted: six primary sections (Overview, Transactions, Vendor bills, Banking, Bookkeeping,
Tools) instead of ten equal tabs; the review's accounting vocabulary (Chart of accounts, Journal entries,
Opening balances, Owner equity, Bookkeeping); an operator-first Overview built from money and outstanding
work; a net trial balance moved to Reports; a three-line Tenant ledger reconciliation; pending events
classified by cause; closed-period blocking; Admin-only opening balances, closing and owner equity; and a
read-only account detail page. See ADR-039's revision and the [audit](../design/accounting-audit.md).
