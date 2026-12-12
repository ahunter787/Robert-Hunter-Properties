# E6 — Post-tenancy charges with their evidence

**Status:** Building
**Kind:** Additive — remedial charges after a tenancy ends, with their just cause
**Register:** `docs/extensions.md` §7
**Decision:** [ADR-036](../decisions/ADR-036-post-tenancy-charges.md)
**Depends on:** Phase 6 documents (ADR-022) · move-out settlement (ADR-031) · B1 readiness §9 (ADR-032)

## What this is

The owner's answer to P4-Q3, in their words: *"Wait for Phase 6 so a charge always has its evidence."*
Phase 6 exists, so a tenancy that has ended can now take a remedial charge — damage, cleaning, unpaid
rent, a returned payment, an early-termination fee — instead of reopening the tenancy to bill it.

Every such charge carries its just cause: a **reason code**, the **lease clause** it rests on, and
**staff-only evidence** filed against the tenancy. Unpaid rent is the one exception; the ledger is its
own evidence.

## What exists in the code today

- `ChargeKind.POST_TENANCY` with `post_tenancy_reason` and `lease_clause`; both frozen once written.
- `ChargeEvidence` — append-only links from a charge to `documents.Document`, unique per pair, `PROTECT`
  on both sides, staff-only and limited to the same tenancy.
- One relaxation in the service: `refuse_if_not_chargeable(lease, post_tenancy=True)` permits an ended
  tenancy. A settled account still refuses; recurring rent is never generated after an end.
- The screen at `/manage/ledger/leases/<pk>/post-tenancy-charge/new/`, offered on an ended, open
  tenancy; the ledger lists each charge with its reason, clause and evidence links.
- **The move-out home** (ADR-040): ending a tenancy lands on `/manage/leases/<pk>/move-out/`, which
  lists the balance, deposit, optional post-tenancy charge and statement as steps, and offers settlement
  only when nothing is outstanding. Both financial routes into the lease build the same E6 context, so
  the action no longer disappears depending on the route taken.
- **Evidence without a detour**: the charge form links to the document uploader with
  `return=post-tenancy`, which files the evidence staff-only and returns to the charge form.
- Posting: damage and cleaning → 4350, unpaid rent → 4000, NSF / early termination / other → 4900, via
  seeded `charge.POST_TENANCY.*` mappings.
- A retained deposit applied against the charge posts Dr 2300 / Cr 1200; nothing is posted for the
  withholding itself, and `deposit_control_tie()` reaches zero after application.

## UX pilot follow-up (December 2026)

The December UX review walked the move-out flow and confirmed the canonical home while finding remaining
handoffs. These sit under [E21-A](E21-workflow-pilots-and-return-path.md); the financial rules do not change:

- add `docs/design/move-out-route-map.md` covering every route, action, caller, method, permission,
  destination and return path;
- carry the invoking origin through deposit save, reviewed-credit application, evidence upload, cancel,
  review and error states — Move-out returns to Move-out, the ledger to the ledger, the statement to the
  statement with a visible continuation;
- preserve charge details when evidence is uploaded from the charge form (the uploader currently opens a
  fresh form);
- derive eligibility for applying a retained deposit from the reviewed-credit source and eligible charge
  targets, and use it wherever the action is offered;
- audit duplicate routes/actions, redirect obsolete GETs to their successor and review every POST.

Owner walkthrough remains the release gate.

## What is open

- Owner review of the screen on real move-out data before it is called released.
- The move-out statement does not yet print the evidence list beside each deduction; it shows the
  charges, and the ledger shows the evidence.
- No email or notification accompanies a post-tenancy charge; the tenant sees it on their statement.

## Deliberately not built

Recurring charges after an end; post-tenancy charges on running tenancies; editing or deleting a filed
charge or its evidence; any tenant-facing evidence upload; automatic statutory-deadline enforcement
(the 31-day ORS 90.300 deadline is recorded as an E5 follow-up).

## How to verify it

- `make test` — `tests/ledger/test_post_tenancy_charges.py`, `tests/accounting/test_post_tenancy_posting.py`,
  `tests/leases/test_move_out_workspace.py`.
- Walk `/manage/accounting/` after a charge: the journal shows the mapped income account and the AR line.
- End a tenancy, raise a damage charge with a photo, retain the deposit against it, and watch the
  deposit control tie fall to zero.
