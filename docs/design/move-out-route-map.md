# Move-out route and action map

**Status:** implemented for the December 2026 UX slice; owner walkthrough remains the release gate
**Related:** [ADR-040](../decisions/ADR-040-move-out-workspace.md) · [E21](../extensions/E21-workflow-pilots-and-return-path.md) · [E6](../extensions/E6-post-tenancy-charges.md)

The canonical home is the tenancy's Move-out section (`leases:lease-move-out`), reachable from the
tenancy (`leases:lease-detail`, forced Move-out section) and the rent ledger (`ledger:move-out`). Both
render the same workspace, blockers and history.

| Action | Route | Caller / origin | Destination after success or cancel |
| --- | --- | --- | --- |
| Open Move-out | `GET /manage/leases/<pk>/move-out/` | Tenancy section, rent ledger, blocker links, owner attention | The workspace; a bookmark without origin falls back to the tenancy by default |
| Record deposit outcome | `GET/POST ledger:deposit` with `?origin=move-out` | Move-out, tenancy ledger | Move-out when the origin is move-out; otherwise the tenancy ledger. Cancel uses the same destination |
| Apply reviewed credit / retained deposit | `GET/POST ledger:credit-apply` with `?origin=move-out` | Move-out (only when held deposit **and** a target exist), tenancy ledger | Move-out when the origin is move-out; otherwise the ledger. Confirm, cancel and error states keep the origin |
| Upload evidence from the charge | secondary submit `action=upload-evidence`; `documents:upload?lease=<pk>&return=post-tenancy` | Post-tenancy charge form | Returns to the prefilled charge form; the session draft keeps description, amount, due date, reason and clause |
| Raise post-tenancy charge | `GET/POST ledger:post-tenancy-charge` | Move-out, ledger | Move-out; evidence must be staff-only and attached for non-rent reasons |
| Open final statement | `GET ledger:move-out` | Move-out, ledger | The statement; its address/issue actions return to the statement |
| Settle | `POST leases:settle` | Move-out and statement, only through `settlement_blockers` | Rechecked in a transaction; the action is not offered while a blocker remains |

## Deliberate retentions

- `leases:lease-detail` and `ledger:lease-ledger` both stay: one is the tenancy workspace, the other the
  money-first workspace. They render the same Move-out section and are not duplicate tasks.
- The Move-out page, statement and ledger each expose distinct actions (deposit recording, credit
  application, statement issue, settlement); none was collapsed into another.
- Obsolete GET entry points found in this slice were redirected to their successor. New POST routes were
  not added for navigation; the origin is a whitelisted query value, checked server-side against the same
  lease.

## Verification

`tests/leases/test_move_out_workspace.py` covers both starts, return paths, the evidence draft,
retained-deposit eligibility, settlement blockers and role checks. `tests/test_ux_workspaces.py` covers
the charge draft and deposit origin. A browser walkthrough at 1440 and 500 widths remains for owner
review.
