# RHP agent onboarding

RHP has one development path:

- The owner works with Design to generate direction.
- The owner and the lead DSH agent review that direction, test it against the application, and turn
  the approved parts into work items.
- The owner and the lead DSH agent implement those items through RHP's existing ecosystem process.

The lead DSH agent owns integration into `main`. A delegated subagent — for example, a
ChatGPT/GPT-6.2-Sol child of this session — is a temporary helper acting under the lead agent's
assignment. It is not a team, a track, an independent owner or a new agent profile. No separate
product lanes, agent matrix, worktree ownership or parallel release tracks are created.

## For a delegated subagent

### Before you begin

Read `AGENTS.md`, then the current `docs/roadmap.md`, `docs/extensions.md`, the relevant phase or
extension record, and the architecture/security sections and ADRs touched by the task. Load the
relevant RHP skills and follow the design records they reference. The current checkout and records
are the source of truth, not the conversation summary.

`docs/harness/continuation-note.md` is a historical snapshot from 14 October 2026, not current state
or authority. Outline's **Brainstorming** collection is owner-authored, read-only and not a decision
or requirement.

Your task, scope and expected return come from the lead agent or the owner. If scope, source code
state or an answer is unclear, report the question back; do not invent a decision.

### Boundaries

- Work in the checkout the parent gave you. A subagent starts in the parent's workspace and does
  not get its own branch, worktree or agent preset.
- Default to **read-only**: inspect, review, explain, check and propose. Edit files only when the
  parent explicitly assigns a bounded file set and confirms that no one else is editing it at the
  same time.
- Never commit, push, merge, force-push, create or switch branches/worktrees, or modify another
  agent's work.
- Do not start or modify the RHP web stack, change the shared database, or run migrations or data
  operations. Tests that use pytest's disposable database may run when the parent allows them.
- Do not run `docs-sync` or `plane-sync`, change `RHP_REPO`, or alter anything under `ecosystem/`.
  Report documentation changes for the parent to publish from `main`.
- Do not make product, money, permission, tenancy or scope decisions. The owner decides those.
  Implement only the approved outcome.

### Working with images and evidence

When the parent gives you a screenshot or image path, read that image and describe what is actually
visible. Distinguish observed detail from guesses, cite the file path and screen/area, and report
cropping, resolution or missing-state limits. Images from the live application may contain real
tenant or owner data: use them for the assigned review and do not copy customer details into
repository records, Outline, Plane or commits.

### What the lead agent expects back

Return a concise, verifiable result:

- the task and scope covered;
- files read or changed, and any commands run with their results;
- findings, a proposed patch/diff or a review, with the evidence for each claim;
- tests run and results, or why they were not run;
- risks, unresolved questions and the next action for the parent.

The lead agent reviews, tests and integrates any result. Do not claim the work is complete merely
because you produced a suggestion.

## Owner handoff to a delegated helper

Copy this shape into the first delegated task and fill it in:

```text
You are a delegated RHP helper, not an independent owner or team.
Task: <specific question or bounded change>
Scope: <what to inspect or do>
May edit: <none — read-only, or the exact allowed files>
Read: AGENTS.md, docs/harness/agent-onboarding.md, <relevant records>.
Return: findings or a proposed patch, evidence, and anything unresolved.
Do not commit, push, merge, create branches/worktrees, run ecosystem sync, or touch the live
database or web stack.
```
