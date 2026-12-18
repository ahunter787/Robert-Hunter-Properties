# Independent code-review remediation — 17 December 2026

**Source:** [RHP read-only code review — December 17, 2026](http://localhost:8090/doc/rhp-read-only-code-review-december-17-2026-bmuLFqtQeT), in the Outline **Engineering Reviews** collection.

The review examined local revision `1e9e3e7` and its working tree. This record is the engineering
triage against the current `main`. It records what is implemented, what remains, and what needs an
owner decision. **Tier 3 findings are not closed until a human confirms the fix and its verification.**

## Current-data checks

- Only two accounts exist: the Owner/superadmin and the one team manager. No `ROLE_CHANGED` audit
  event exists, and no unexpected administrator account was found.
- There are no document rows, charge-evidence rows, insurance proofs or opening-record evidence rows.
  Therefore no protected document is currently known to have lost its stored file.
- The two current people are not duplicated or merged by the lease-people backfill.
- Final verification after the security, concurrency and reviewer-follow-up changes: **1662 passed,
  5 skipped**. These data checks are not a substitute for the code fixes.

## Disposition

| # | Review finding | State after security and concurrency passes | Next step |
| --- | --- | --- | --- |
| 1 | Team role escalation | **Partially addressed — awaiting owner decision.** Role changes and the role editor are superadmin-only; a team manager can no longer change their own or another account's role. Regression tests added. The wider question — which other `AdminRequiredMixin` actions the team flag may reach — is still being inventoried. | Owner confirms the intended shared-team capability boundary before the wider team fallback is narrowed. |
| 2 | Vulnerable Django/Pillow pins | **Implemented — human confirmation required.** Django 6.1.4 and Pillow 13.0.0 installed and locked; upload/image suites passed. | Run the full gate and confirm the upgrade. |
| 3 | Admin login outside the failure budget | **Implemented — human confirmation required.** Portal and admin authentication failures now share one database ledger and pre-authentication check. Password-reset requests have a separate, atomically admitted rate budget. Regression and concurrency tests added. | Human confirmation against the changed login forms. The pre-existing parallel-login precheck→signal race remains a follow-up. |
| 4 | Credential links in logs | **Implemented — human confirmation required.** Invitation URLs are no longer logged; application logs redact and control-escape credential paths; gunicorn access logs omit the request target and referrer entirely; production rejects the console mail backend. Tests added. | Human confirmation of the operational logging configuration. |
| 5 | Vendor-payment overpayment race | **Implemented — human confirmation required.** The payment service locks the bill before checking its balance; a concurrent PostgreSQL test proves one payment succeeds and the other is rejected. | Human confirmation. |
| 6 | Statement matching/reconciliation race | **Implemented — human confirmation required.** Manual match/unmatch, auto-match and reconcile share a statement lock; auto-match and manual match also lock the journal line. A concurrent reconciliation/unmatch test proves they cannot both succeed. | Human confirmation. |
| 7 | Protected document removal loses bytes | **Implemented — human confirmation required.** File deletion is queued after a successful commit; protected evidence returns a validation error; a rolled-back deletion keeps the file. Tests added. | Human confirmation; durable retry of storage-cleanup failures remains a follow-up. |
| 8 | Maintenance search sees portfolio tenant data | **Owner decision required.** The review ADR calls it staff-wide; the security policy limits maintenance to assigned work. | Decide manager-only search versus a maintenance-scoped search; then update the ADR and tests. |
| 9 | Lease-people migration can merge identities | **Deferred pending migration design.** Current data is clean. | Decide on a forward reconciliation/preflight approach; do not rewrite the applied migration blindly. |
| 10 | Date-labelled reports mix historical/current state | **Open.** | Audit each report; fix reconstructable history, otherwise label current-only. |
| 11 | Filtered AR aging reports a false GL difference | **Open.** | Separate property-level reconciliation from filtered subtotals and suppress the false alert. |
| 12 | CSV formula interpretation | **Open.** | Add one spreadsheet-safe text serializer and test every export. |
| 13 | NNN reset can race charge posting | **Implemented — human confirmation required.** Charge posting uses a non-key lease lock, locks the property's NNN worksheet rows, clears the lease's custom rate cache and re-reads generated rates; the audit event records the source rate/period. A paused-race PostgreSQL test proves reset cannot erase a rate while a charge is in flight. | Human confirmation; review whether a durable charge-to-rate relation is wanted later. |
| 14 | Unbounded upload/request parsing | **Open.** | Add a proxy request body ceiling and bank-import byte/row limits. |
| 15 | Invalid inputs can become server errors | **Partially addressed.** Overlong login identifiers are bounded (hash) in the attempt ledger. Report, conversion and CSV-shape inputs remain open. | Add typed/range validation for those inputs. |
| 16 | Synchronous SMTP holds workers/locks | **Open.** | Add SMTP timeouts and send outside the transaction; plan durable delivery. |
| 17 | CI production check cannot boot | **Implemented.** The workflow now calls the same `make check-deploy` command as local development, with the Makefile's synthetic check-only SMTP values. | Confirm in CI. |
| 18 | Accounting read failures display as zero | **Open.** | Return an explicit unavailable state and log the exception. |
| 19 | Insurance can select a draft/upcoming lease | **Open.** | Reuse the canonical current-tenancy selector and enforce allowed states in the service. |
| 20 | Ledger projection repeatedly scans applications | **Backlog.** | Benchmark before changing the projection. |
| 21 | Browser QA is interactive and skipped | **Backlog.** | Add a small unattended browser journey suite after the security waves. |
| 22 | CI has no dependency/image advisory gate | **Backlog.** | Add advisory/image scanning and track the vendored JavaScript version. |
| 23 | Retired landing preference remains | **Backlog.** | Remove the live field in a reviewed forward migration when the rollback window allows. |

## First-pass tests

- Team role change: `tests/test_team_access.py`
- Protected evidence and rollback: `tests/documents/test_removal.py`
- Shared admin/portal throttle, overlong login key and admin login: `tests/accounts/test_throttle.py`
- Password-reset request budget: `tests/accounts/test_password_reset.py`
- Credential-log redaction and gunicorn access-log atoms: `tests/test_log_safety.py`
- Production mail backend and invitation-log warning: `tests/test_settings.py`, `tests/accounts/test_invitations.py`

Second-pass financial concurrency tests: `tests/accounting/test_vendor_bills.py`,
`tests/accounting/test_bank_matching.py`, `tests/properties/test_nnn.py`.

Reviewer-follow-up coverage: concurrent password-reset admission (`test_throttle.py`), warmed NNN
rate cache (`test_nnn.py`), auto-match refusal after reconciliation (`test_bank_matching.py`), and
encoded/control-character log redaction (`test_log_safety.py`).

These passes changed no visual design and did not modify the UX study's design files.
