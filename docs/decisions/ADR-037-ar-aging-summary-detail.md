# ADR-037: AR aging — Summary and Detail, reconstructed as of a date

- **Status:** Accepted — from the owner's industry-standard review of the report
- **Date:** 2026-12-02
- **Depends on:** the tenant sub-ledger and its persisted allocations (ADR-008, ADR-028), the B1 journal (ADR-032)
- **Touches:** `apps/ledger/aging.py` (new), `apps/accounting/reports.py`, `report_views.py`, the AR aging screen, AP aging's labels, `post_journal`

## Decision

AR aging keeps its buckets, charge-level detail, as-of date, totals and CSV, and adds:

1. **Summary and Detail views**, Summary by default. Summary aggregates by property and lease — primary
   tenant name, unit, the bucket figures, Unknown, and the total — and each lease expands into its
   outstanding charges through a native `<details>` disclosure (no round trip, no fragment jump;
   `docs/design/layout-primitives.md` §1).
2. **Filters** for property, lease (the desk's existing lease search over tenant/unit/property) and
   charge type. CSV carries the same filters and authorization as the screen.
3. **`91+`** instead of `90+`, so no age falls into two labels. AP aging gets the same correction.
4. **Unknown age** is its own column. A brought-forward balance has no verified original due date
   (ADR-027), so it is shown but never aged into a bucket that would imply evidence. When a repayment
   plan exists, its installments are confirmed dates and are aged normally.
5. **Unapplied receipts** are shown, and **credits held** (2400) are presented as a separately classified
   liability rather than netted into AR.
6. **As-of reconstruction.** Every fact is read at the date it took effect in the journal:

   | Fact | Effective date |
   |---|---|
   | Charge | `due_date` |
   | Adjustment | the corrected charge's due date |
   | Receipt / reversal | `payment_date` |
   | Allocation / release | `FundsApplication.created_at` |
   | Opening credit | its due date, plus applications by created date |
   | Withheld-deposit application | the allocation's date |

7. **The report proves itself.** Open charges (aged) − unapplied receipts + scheduled repayments must
   equal the AR control account (1200) at the same date; the difference is shown and is a defect, never
   adjusted away. *Scheduled repayments* are a plan's future installments on a charge already posted to
   AR: they are not yet due, but they are already receivable. A charge not yet due (not posted) is shown
   separately as a memo and is not part of AR. `ar_control_tie()` reconstructs both sides as of the date,
   so a past-dated tie means something.

## Two defects fixed on the way

- **The property dimension was missing from every journal line.** `post_journal` derived the property
  from the lease *after* building the lines, so lease-sourced lines posted without it — against ADR-032's
  "property dimension on every line". Fixed at the source, with a data migration backfilling existing
  lines from their entry. Property-scoped reports and the filter above depend on it.
- **The control tie compared an as-of GL against today's sub-ledger**, so any past date was meaningless.

## Deliberate compromise

Corrections are dated to the original charge (as the journal records them), so a past-dated report
reflects corrections known today. The report reconciles with the books; stricter point-in-time
correction dating would be a separate decision.

## Alternatives rejected

- **Keep the current-date-only computation** for the as-of parameter: it understates every historical
  report and cannot reconcile.
- **Silently drop unknown-age balances** (what the report did): it hides real money and makes a tenancy
  with only starting debt look settled.
- **A sixth Owner role** for this report: not needed; managers, admins and superadmins already hold it,
  and E19 records the ownership question separately.

## Consequences

- New `apps/ledger/aging.py` is the single as-of read; the screen, CSV, report index and `ar_control_tie`
  all use it.
- No schema changes; one data migration backfills the property dimension.
- Tests: `tests/accounting/test_ar_aging.py` covers buckets and boundaries, future charges, partial
  payments, allocations made after the as-of date, unapplied receipts, unknown age, repayment plans,
  summary/detail equality, filters, CSV, the deposit application, authorization and the AR identity.
- Out of scope: a business/company name field (the summary shows the primary tenant today), automated
  collections, predictive delinquency, saved report definitions, PDF.
