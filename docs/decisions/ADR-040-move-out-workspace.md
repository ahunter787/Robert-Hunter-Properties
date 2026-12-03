# ADR-040: One move-out home, and the lease as the owner of its jobs

- **Status:** Accepted
- **Date:** 2026-12-03
- **Work item:** RHPDEV-120 (E6)
- **Depends on:** ADR-017/ADR-020 (occupancy vs financial account), ADR-031 (move-out settlement), ADR-036 (post-tenancy charges)

## Context

Testing E6 showed the financial work was technically right but had no path. Ending a tenancy returned
to the generic lease page; the settle screen offered the act before the work and answered a refusal with
a sentence that named the ledger without linking it; the move-out statement, deposit register and ledger
each linked to a different subset of the story. The same ended lease also lost its E6 actions depending
on which route the reader took: `LeaseLedgerView` supplied `post_tenancy_charges` and
`can_raise_post_tenancy_charge`, while `LeaseDetailView` — the route ending a tenancy returns to — did
not, although both render the same template.

## Decision

1. **The lease owns its move-out.** Ended tenancies gain a **Move-out** section in the lease workspace
   (`?section=move-out`, canonical `/manage/leases/<pk>/move-out/`). Ending a tenancy, the ledger's
   account-status card, the statement and the deposit register all lead there; the Move-out home leads
   out to the ledger, deposit register, post-tenancy charge form, statement and settlement, and every
   one of those returns to it.
2. **The lease owns its E6 actions too.** The post-tenancy charge context is built once in
   `LeaseDetailView`, so the lease route and the ledger route cannot diverge.
3. **Blockers are data.** `settlement_blockers(lease)` returns every unmet prerequisite with a code, a
   message and the screen that resolves it; `settle_account` raises from the same list. The settle
   screen shows the checklist with links and only renders the form when the list is empty. All blockers
   are shown, not just the first.
4. **Evidence is one step, not a detour.** The charge form links to the document uploader with a
   whitelisted `return=post-tenancy`; the upload files staff-only evidence and returns to the charge
   form. No caller-supplied URL is accepted.
5. **No financial rule changes.** Settlement prerequisites, authorization and money arithmetic are
   untouched. No write-off feature is added; the copy names the ledger actions that already exist.

This is the pilot for the later navigation audit: each job has one home, and related screens link to it
and back. It does not reorganise the sidebar.

## Consequences

- Two route names are added and several redirects change; old URLs still resolve.
- `settlement_blockers` is the single place to add a future prerequisite.
- Tests prove route parity, the blocked/ready settle states, return paths and the evidence upload.
