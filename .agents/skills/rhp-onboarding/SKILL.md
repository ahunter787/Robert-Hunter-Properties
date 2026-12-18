---
name: rhp-onboarding
description: Use at the start of any new RHP agent session, or when joining an owner-approved UX & Design or Business engineering & design workstream, before choosing a branch or editing anything. Confirms the assignment, worktree, team boundary and mandatory development contract.
---

# RHP onboarding

Read the canonical guide at `docs/harness/agent-onboarding.md` before you edit. `AGENTS.md` is the
standing contract; this skill is the entry point that makes the parallel-work rules and the source
order hard to miss.

## Before any edit

1. Read `AGENTS.md`, `docs/harness/agent-onboarding.md`, `README.md`, the current `docs/roadmap.md`
   and `docs/extensions.md`, the relevant phase/extension record and the ADR/design records for the
   work. Load the relevant RHP work skills: `rhp-live-ui` and `rhp-property-ux` for live screens,
   `project-ecosystem` for the shared tooling, and the other applicable installed skills.
2. Confirm your owner-given **track, work item, worktree and branch**. If any are missing, or the tree
   is dirty with someone else's work, stop and ask. Do not choose a task or branch yourself.
3. State the approved scope, current code state and files/components you expect to change. Get the
   code-change plan approved before editing.

## Hard boundaries

- Root `main` at `/Users/Captain/Code/RHP` is the integration tree and the live app on port 8000.
  Work only in the owner-provisioned worktree/clone for your assignment; never write in another
  agent's tree or switch its branch.
- **UX & Design** owns the visual system, navigation, composition, interaction, accessibility and
  shared presentation components. **Business engineering & design** owns models, migrations,
  services, permissions, money/ledger rules, lifecycle/calculation/workflow semantics and domain
  tests. No business logic in templates or browser JavaScript; no visual-system change in a domain
  task. Shared files need an explicit handoff, not concurrent edits.
- One branch carries one approved work item. Do not merge to `main`, push, deploy or force-push;
  only the owner or a delegated integrator integrates.
- Use pytest's disposable database. Do not run `make up`, `make migrate`, `make migrations` or
  activate live data from a branch; do not start another server/port or repoint the root `.env`.
- Edit documentation on your branch. Do **not** run `docs-sync`/`plane-sync`, change `RHP_REPO`, or
  alter `ecosystem/` from a branch; the integration owner publishes after merge. Never modify
  Brainstorming; it is owner-authored, read-only and not a decision.
- Do not copy secrets or commit `.env`, generated assets or another agent's work. Commit only when
  the owner has instructed it.

## Development loop

Read the current records, not memory. `docs/harness/continuation-note.md` is a historical snapshot
from 14 October 2026, not current state or authority. Then implement the smallest approved change,
with a migration for each model change and tests for behavior, especially authorization and money.
Run `make test`, `make lint`, `make check` and `make check-deploy`, plus a screen check where allowed.
Update stale records. Finish with the handoff report from the onboarding guide.

The environment notes — project-local `UV_CACHE_DIR`, `make perms`, `make assets` and the shared
PostgreSQL service — are in the guide. Ask for the owner-provisioned worktree environment instead of
copying credentials.
