# RHP agent onboarding

This is the start-of-session guide for a new agent working on RHP. `AGENTS.md` is the standing
contract; this guide explains how to enter an owner-approved parallel workstream safely and how the
UX & Design and Business engineering & design tracks share the repository without stepping on one
another.

**Do not begin editing until you have read this guide, the current records named below, and your
assignment from the owner.** If the assignment is incomplete, stop and ask. Do not choose a work
item, branch or worktree for yourself.

## Your assignment

The owner's first message must give you:

- the track — **UX & Design** or **Business engineering & design**;
- the work item and its approved scope, including explicit non-goals;
- the exact worktree (or clone) and branch to use;
- any decisions, records or colleagues to consult, and any handoff partner.

If any of those are missing, ask before running a command that changes the checkout. A work item
that is merely proposed, discussed in Brainstorming, or recorded as a recommendation is not approved
work. The owner's assignment prevents that ambiguity.

### Read before planning

1. `AGENTS.md`, this guide and `README.md`.
2. The current `docs/roadmap.md` and `docs/extensions.md`, plus the record for the phase or extension
   you are touching (`docs/phases/README.md`).
3. The relevant `docs/harness/master-spec.md` sections, `docs/architecture.md` and
   `docs/security.md`, the ADRs that govern the work, and the owner-approved design records.
4. The relevant skills: `project-ecosystem` for the development tooling, `rhp-live-ui` and
   `rhp-property-ux` for live screens, and the other installed RHP skills where they apply.
5. The state of the actual checkout: `git worktree list`, `git status`, and the branch you were given.

Read the current records, not memory. `docs/harness/continuation-note.md` is a **historical snapshot
from 14 October 2026**; its branch, permissions, code state and task context are not current
instructions. Use it only for history.

Outline's **Brainstorming** collection is owner-authored, read-only and non-authoritative. Ideas there
are not requirements or decisions. The plan of record is the repository's `docs/roadmap.md` and
`docs/extensions.md`; answers approved by the owner are recorded in the relevant record or decision
sheet. Never edit Brainstorming, and never move its text into an RHP Engineering document.

## Two tracks, one seam

The owner has authorised two parallel tracks. Ownership is about the outcome, not just file names.

| Track | Owns | Does not own |
| --- | --- | --- |
| **UX & Design** — this agent and Design | The user experience: visual system, navigation hierarchy, page composition, interaction, accessibility, content hierarchy and microcopy, shared templates/components, global CSS/JS presentation, UX tests, design and skill records | Business rules, permissions, money/ledger arithmetic, model semantics or data lifecycle |
| **Business engineering & design** | Business truth: models and migrations, services, permissions, money and ledger rules, lifecycle/calculation/workflow semantics, accounting and operational behaviour, domain tests, business decision records | The visual system, shared shell/global style, navigation hierarchy, accessibility or UX-owned component patterns |

The boundary that matters:

- **No business logic in a template or browser script.** Money, permissions, status transitions and
  calculations stay in Python services and the server-side authorization path.
- **No visual-system change in a business task.** The Business track may implement a functional screen
  for its approved work using the existing UX patterns and components. A change to the shared shell,
  global visual language, navigation, accessibility or an existing UX component goes to UX & Design.
- **Shared files are not a free-for-all.** `views.py`, `forms.py`, `urls.py` and the shared test suite
  often carry both concerns. For a spanning change, one owner makes the change and the other supplies
  the acceptance criteria or reviews the seam. Do not edit them on both branches at once.
- **Business rules and scope are owner decisions.** An engineer may recommend a rule, but implements
  only the approved version. Use the owner's decision path; do not infer approval from a discussion,
  a recommendation or Brainstorming.

## Parallel execution contract

The root checkout at `/Users/Captain/Code/RHP` on `main` is the integration tree and the live app on
port **8000**. It is not a team worktree. Do not write product or documentation changes there unless
the owner explicitly assigns that worktree to you.

1. **Your own worktree, your own branch.** Every concurrently editing agent gets a unique worktree
   and branch from the owner. One branch carries one owner-approved work item. Do not share a worktree
   or a branch between concurrent editors.
2. **Never write in another agent's tree.** Do not switch its branch, stash or stage its changes, copy
   from its uncommitted work, or run a formatter or generator there. If a tree you were given is dirty
   with someone else's work, leave it and report it.
3. **Start from the stated baseline.** The owner supplies the worktree and branch from current
   `main`. Before handoff, merge current `main` into your branch and resolve conflicts there. Do not
   merge your branch into `main`, push, deploy, rewrite shared history or force-push; those are the
   owner's or an explicitly delegated integrator's actions.
4. **Do not use the live database or web stack for branch experiments.** Use pytest's disposable test
   database. Do not run `make up`, `make migrate`, `make migrations`, activate tenancies or other
   live data, or start another server or port from a worktree. If you need a browser preview, ask the
   owner to provide a disposable database/port; do not repoint 8000 or the root `.env`.
5. **Do not publish from a branch.** Edit the documentation your work changes on your branch, but do
   not run `docs-sync` or `plane-sync`, change `RHP_REPO`, or modify anything under `ecosystem/`.
   The integration owner publishes after the branch is merged. The ecosystem's containers and
   datastores are shared infrastructure.
6. **Respect hotspots.** Base/shared templates and components, global CSS/JS, `AGENTS.md` and the
   skills, `docs/roadmap.md`, `docs/extensions.md`, settings, URLs and the shared test suites are
   likely to be edited by both tracks. If another active work item is touching one, do not race it:
   request a handoff and let the owner sequence the edits.
7. **Cross-track work is a handoff, not a race.** For a feature that needs both tracks, agree the seam
   first. The usual order is the business/service contract and its tests first, then the UX
   presentation. The owner may choose another order. Do not create a second implementation of the
   same rule or screen.
8. **Stop before guessing.** When the assignment, ownership, an answer from the owner, or another
   agent's uncommitted changes are ambiguous, stop and ask. Do not work around a lock, a dirty tree or
   an unapproved decision.

The owner will specify the branch name. If one is needed, a clear convention is
`rhp-biz-<short-slug>` for the Business track and `rhp-ux-<short-slug>` for UX & Design. Do not create
placeholder branches or a new worktree until there is a named work item. The owner may provision an
independent clone instead of a worktree; the same boundaries apply.

An example **for the owner**, after naming a work item:

```bash
git -C /Users/Captain/Code/RHP worktree add .worktrees/business-<slug> \
  -b rhp-biz-<slug> main
```

The owner provisions that worktree's local environment outside git (`.env`, dependencies and any
other untracked setup). Never commit those, copy secrets into a branch, or recreate them without
being asked.

## The development loop

1. **Inspect** the checkout, the relevant records and the existing patterns. State the approved
   scope, the current state and the files/components you expect to change in a short plan.
2. **Get plan approval** before editing. An owner-approved assignment is not permission to skip the
   code-change plan. Load the applicable UI/design skill before changing a screen.
3. **Implement only that scope.** Prefer straightforward Django and the standard library. Ask before
   adding a dependency. Add a migration for every model change and tests for the behaviour you add;
   authorization and money first.
4. **Run the full gate**: `make test`, `make lint`, `make check` and `make check-deploy`. Exercise
   the affected screens where the assignment allows it. Never claim a test passed without running
   it, and report every known failure.
5. **Update stale records** on your branch and leave the owner/integrator to publish them.
6. **Commit only when the owner has instructed it** for that assignment. Do not commit another
   agent's work. Push, merge and deployment need explicit owner authority.
7. **Hand off** using the report below. The owner integrates; the task is not finished merely because
   the local tests pass.

The technical non-negotiables in `AGENTS.md` still apply in full: `Decimal` money, immutable
financial history, server-side authorization, tenancy scoping, protected uploads, no secrets in the
repository, the existing `accounts.User` model, and the excluded product features.

An owner-approved parallel work item is an exception to the default one-phase-at-a-time sequencing.
It is **not** permission to start another phase, another extension or unassigned work.

### Environment notes

- The live stack and the test suite's PostgreSQL service are shared. Tests create and use a
  disposable test database; they must not mutate the application's live rows.
- If `uv run` cannot write its cache from this workspace, use the project-local writable cache
  (`UV_CACHE_DIR=/Users/Captain/Code/RHP/.uv-cache`) or the owner-provided environment. Do not change
  project settings to work around a local permission.
- If Django cannot read a file in the checkout, the repository has a `make perms` target. CSS changes
  require `make assets`; generated `static/css/rhp.css` is not committed.
- Ask for the owner-provisioned worktree environment rather than copying `.env` or credentials.
- Check `README.md` for the current start/test commands and `ecosystem/README.md` for the shared
  development tooling. The commands in `AGENTS.md` remain the short version.

## Handoff report

At the end of a work item, report:

- the work item and track, branch and commits;
- what changed, by surface and file, and what was explicitly left alone;
- decisions relied on, and questions still waiting for the owner;
- migrations and data considerations;
- the tests/gates actually run and their results;
- the handoff contract for the other track (data, permissions, routes, states, labels or fixtures);
- known limitations and the next action for the owner.

## Owner handoff message

Copy this into the new agent's first message and fill in the blanks:

```text
You are working on RHP's Business engineering & design track.
Work item: <Plane item or approved record>
Worktree: <absolute path>
Branch: <branch name>, from main at <commit>
Scope: <approved outcome>
Not in scope: <explicit exclusions>
Read first: AGENTS.md, then load the rhp-onboarding skill and read
docs/harness/agent-onboarding.md; then read <relevant phase/extension/ADR/design records>.
Return a written plan naming the files and seams before you edit anything.
Work only in this worktree; do not touch root main, another worktree, the live database, the 8000
stack, ecosystem containers or documentation publishing.
```
