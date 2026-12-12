# E21 — Workflow pilots and the return-path standard

**Status:** Building — E21-A implemented; owner walkthrough and E21-B recovery pilot remain
**Kind:** Presentation and verification — proves the navigation standard on two real workflows before any
workspace redesign
**Register:** `docs/extensions.md` §16
**Related:** [UX review — December 2026](../design/ux-december-2026.md) · [ADR-040](../decisions/ADR-040-move-out-workspace.md) · [E6](E6-post-tenancy-charges.md) · [E10](E10-property-accounting.md) · [E2](../decisions/ADR-014-property-responsibilities.md)

## What this is

The December 2026 UX review's first instruction is to prove RHP's navigation standard on two real
workflows before restructuring the shell. This extension owns those pilots and the reusable rule they
establish: **every supported action has a canonical screen, every entry point has a defined outcome and a
return path, and superseded implementations are removed or explained.**

It is not a redesign. It uses the existing Django views, domain services, ledger and E20 accounting
workspace.

## Slices

### E21-A — Move-out pilot (E6/RHPDEV-120)

The canonical home already exists (ADR-040). This slice closes the gaps found in source review:

- create `docs/design/move-out-route-map.md`: every route, template, action, caller, method, permission,
  destination, return path, disposition and verification;
- carry the invoking origin through deposit save, reviewed-credit application, evidence upload, cancel,
  validation errors and intermediate review — from Move-out the return is Move-out, from the ledger it is
  the ledger, from the statement it returns to the statement with a visible continuation;
- preserve charge details when evidence is uploaded from the charge form (today the uploader returns a
  fresh form);
- derive eligibility for applying a retained deposit from the reviewed-credit source and eligible charge
  targets, and use that one rule wherever the action is offered;
- keep deposit recording, credit application, statement issue and settlement as distinct actions; each
  blocker links to its screen; settlement remains server-checked;
- audit duplicate routes/actions and retire confirmed duplication, redirecting obsolete GETs to their
  successor and reviewing every POST separately.

**Acceptance:** both starts (Tenancy, Rent & Payments) reach the same workspace with the same state; every
task returns as specified; bookmarked direct URLs fall back safely; an early end with a balance and a
recorded deposit keeps the obligation; partial/full retention, exhausted credit and no eligible target are
walked; role checks hold on direct GET/POST; evidence remains staff-only; ledger, deposit control and
accounting entries agree after charge/application/correction; owner walkthrough recorded.

### E21-B — Commercial expense recovery pilot

Walk the existing E2/E10 workflow: bill entry → allocation review → saved versus posted charges → the
tenant's own statement and explanation, entered from the property and from the recoveries desk. Verify
rounding, vacant-unit share, permissions, tenant isolation, later due-date posting, and that HTML,
drill-down and CSV agree for the same filters. AR aging is not the recovery trail.

Record any missing contextual report link as a finding. A new recovery report is a **separate scope
decision**, not part of this pilot.

### E21-C — The return-path standard

Turn the two pilots into the rule the later workspaces use: canonical screens, explicit entry/exit paths,
preserved query state and filters, safe fallbacks for bookmarks and invalid origins, and a registry of
retired GET/POST endpoints. Record the route map and cleanup summary alongside the first implementation.

## Open questions for the owner

| # | Question | My recommendation | Your answer |
| --- | --- | --- | --- |
| E21-Q1 | Which events belong in Robert's **needs attention** — decision, awareness — versus routine Operations work? | Decisions/approvals, material arrears or collections risk, tenant-business interruptions and significant unbudgeted spend; routine work stays in Operations. Derive from existing records, no approval model yet. | *(awaiting)* |
| E21-Q2 | Final Operations menu labels, and the one operating-finance entry? | Today, Properties, Tenancies, Rent & Payments, Maintenance, Inbox; finance entry named after the pilot (vendor bills, costs, recoveries). | *(awaiting)* |
| E21-Q3 | Does the Business overview replace the current staff dashboard for Robert, or sit alongside it? | Replace only for SUPERADMIN; Managers keep Operations. Same account and permissions either way. | *(awaiting)* |

## Deliberately not built

A new dashboard framework, an approval workflow, a new recovery report, a new role, and any change to
ledger/accounting rules. The prototype's fictional cases are not implementation authority.

## How to verify it

Desktop and phone walkthroughs of both pilots with synthetic records; `docs/design/move-out-route-map.md`
reviewed in the PR; `make test`, `make lint`, `make check`, `make check-deploy`; role tests for every
direct endpoint touched; owner walkthrough before E6 is treated as released.


## Implementation notes (2026-12-12)

E21-A is implemented: [move-out route map](../design/move-out-route-map.md), origin-aware returns, the
session-backed evidence draft, and one retained-deposit eligibility rule. E21-B has not yet been walked
with the owner; the recovery desk now links vendor bills and AP aging. The owner walkthrough remains the
release gate.
