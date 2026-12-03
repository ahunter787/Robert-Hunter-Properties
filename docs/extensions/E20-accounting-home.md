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
   `/manage/accounting/?section=`. Sections: Overview, Journal, Accounts, Book checks, Starting balances,
   Vendor bills, Banking, Accountant exports, Owner money, Period close. Old section URLs redirect with
   their query strings; drill-downs and forms keep their own URLs inside the same shell.
3. **Book checks** — the trial balance, the tenant-accounts comparison and the pending-events count in one
   place, with **Post pending entries** (dry run, then confirm) for Admin and above, audited. A remaining
   difference is explained, never adjusted.
4. **Plain language** — human journal and mapping labels, raw identifiers behind a *Technical details*
   disclosure, corrected copy, and the tab names *Journal*, *Accounts*, *Book checks*, *Starting balances*,
   *Banking*, *Accountant exports*, *Owner money*, *Period close*.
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
