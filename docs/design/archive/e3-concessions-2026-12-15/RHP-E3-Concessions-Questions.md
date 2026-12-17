# E3 Concessions — questions for owner (archived 15 December 2026)

**Archived historical questions — not the current decision sheet.** The current questions are in the [E3 decision sheet](../../e3-concessions-decisions.md). Retained for design history; see the [archive note](README.md).

**Prepared:** 15 December 2026  
**Status:** E3 remains Proposed. No code or schema exists for concessions; this is the question sheet needed before a design record can be written.
**Companion architecture packet:** [RHP-E3-Concessions-Discovery.md](RHP-E3-Concessions-Discovery.md)

## What is already settled

- **E3 keeps its own design.** It is not folded into the charge-lifecycle work. The owner's 2022 example — a six-month deferral, Q3/Q4 payments conceded, and a fifth half-year added — is the reference case. See [ADR-017](.worktrees/e23/docs/decisions/ADR-017-charge-lifecycle.md) and the [E3 register section](.worktrees/e23/docs/extensions.md).
- **Concessions are already three things:** forgiveness, a deferral plan, and an associated term extension. The old "fold into the charge lifecycle?" question was answered by re-scoping E3 (Plane `RHPDEV-118`, comment 7 October 2026). That issue is still displayed as In Progress but its question is resolved.
- **The tenant sees the concession's wording.** It is a decision about the tenant, so the tenant-facing wording is separate from the office's internal reason; internal shorthand must not appear on tenant pages.
- **Forgiveness uses the existing adjustment mechanism.** `create_adjustment` records a dated correction against a charge with a reason; the original charge remains. There is no general concession/deferral/amendment record.
- **No general deferral mechanism exists yet.** `RepaymentPlan`/`RepaymentInstallment` currently schedule **starting debt** from onboarding reviews only, not ordinary rent charges.
- **No concession-specific term-extension record exists.** A lease has an `end_date`; there is no general amendment/extension agreement carrying the concession's terms.

There is currently **no open E3 question list in the E3 record**; the register only carries the 2022 example and the tenant-wording decision. The questions below are the remaining owner decisions needed to turn that example into an implementable design.

## Questions needed before design

**Q0 — Scope home.** The current E3 record names forgiveness, a deferral plan and a term extension. The Design request adds permanent rent modifications, temporary rent reductions and RHP NNN absorption. Are all six E3, or do any belong in a separate extension/phase?


### 1. Reconstruct the 2022 example in RHP terms

The record has the effect, not the mechanics. Please fill in what actually happened:

- **Q1a — What was conceded?** Was it the full Q3 and Q4 2022 rent for each tenant, part of it, or specific charges? Were any payments already received for those months?
- **Q1b — What did "deferred the lease for 6 months" mean?** Were the same rent charges left in place with later due dates, was rent not charged for six months, or was it a payment plan? Was any deferred amount collected later? If so, when and in what shape?
- **Q1c — What did the fifth half-year do?** Was it six months added to the end of the lease at the same rent/schedule? Was it the consideration for the concession? Was a new lease document or amendment signed, and did the term extension take effect at the end of the original term?
- **Q1d — What did the tenant receive in writing?** A letter, a revised lease, an invoice note, or a separate agreement?

### 2. Record shape

Should a concession be **one agreement** that can carry all three effects (forgiveness + payment schedule + term extension), or separate linked actions — an adjustment, a repayment plan and a lease change — under one audit trail? What should staff open first when a tenant asks for help: a "concession" record, or the individual rent/lease screens?

### 3. Scope of what can be conceded

- Can it cover rent only, or also NNN, unit-specific expense recoveries, manual charges and late fees?
- Is it limited to current/future rent, or can it reach already-posted months?
- Can it be a full month only, or a partial amount? One-off, or a recurring standing reduction?
- Can one concession cover multiple tenants or units, or is it always tenant/lease-specific?

### 4. Forgiveness mechanics

- Is forgiveness a **decrease adjustment against specific posted charges**, a credit on the account, or a changed amount on a future bill?
- If the tenant has already paid the charge, is the result a credit on account, a refund, or a reduction of future rent?
- Does forgiveness change the lease's stated rent/rent schedule, or is it only a one-time ledger decision?
- Should the tenant-visible wording appear on the affected bill, in a separate notice, or both?

### 5. Deferral mechanics

- Does a deferral **move the due date of the existing charge**, create a **schedule of installments**, or suspend charging and resume later? (This determines whether the original charge stays past due under the agreement.)
- If installments, what are the start date, frequency, length and amount rules? Are missed installments late/defaulted? Are late fees charged on the deferred portion?
- Should the existing `RepaymentPlan`/`RepaymentInstallment` machinery be reused for E3, or must E3 have its own agreement/schedule because this is not starting debt?
- How should deferred amounts read to the tenant and staff: current, past due, upcoming, or "deferred by agreement"? What happens to the aging/AR reports?

### 6. Term extension mechanics

- What changes: the lease `end_date`, the rent schedule for the added period, the lease document, or all three?
- Does the extension use the same rent/step-ups/NNN/responsibilities as the original term, or new terms?
- What if the lease is already past its end, month-to-month, or has a renewal pending? What happens if the tenant leaves early or the account is settled?
- Is the extension a condition of the concession (for example, only effective if the tenant signs), or an independent lease change?

### 7. Tenant agreement and evidence

- Is a concession a **staff-recorded decision**, a **tenant-accepted agreement**, or a **signed document**?
- Does the tenant need to accept/acknowledge it in the portal, or is staff entry the record of a paper agreement? Is a signature required?
- Where does the tenant-facing wording live (portal notice, statement line, document upload), and how is it kept separate from the internal reason?

### 8. Authority, limits and audit

- Who can create/approve/change a concession: Owner only, Manager, or both? Does the answer differ by duration or amount?
- What limits, if any, should apply (months, percentage, dollar amount)? Is a second approval needed above a limit?
- What audit event and history should be visible, and who can see the internal reason versus the tenant wording?

## Questions that can follow the core design

- **Default/cancellation:** if the tenant misses a deferred installment, does the concession accelerate, end, or revert? Can staff amend/cancel it after posting? What happens to the term extension if the tenancy ends early?
- **Partial months and move-out:** how do proration, mid-month changes, move-out close-out and ending a tenancy interact with an open concession?
- **Accounting:** does forgiveness/deferral need a GL/accounting posting, a revenue treatment, or a 1099/business-record effect, or is it a ledger-and-agreement decision only?
- **Multiple concessions:** can they overlap or stack, and what order wins if the rent changes or a new concession is granted?

## Source notes

- [E3 register section](.worktrees/e23/docs/extensions.md) — E3 direction, three parts, tenant wording.
- [ADR-017](.worktrees/e23/docs/decisions/ADR-017-charge-lifecycle.md) — E3 keeps its own design.
- [Phase 4 record](.worktrees/e23/docs/phases/phase-04-rent-ledger.md) — current extension note; its “may merge into charge lifecycle” sentence is superseded by ADR-017 and should be cleaned up when E3 is opened.
- [Tenancy workspace E3 boundary](.worktrees/e23/docs/design/tenancy-workspace.md) — E3 remains proposed; no inferred chain.
- Plane `RHPDEV-118` — the fold question and the owner's 2022 example; `RHPDEV-106` is the E3 mirror item.
