# E3 — Lease Amendments and Concessions: decision sheet

**Status:** Decisions recorded 17 December 2026. E3 is **Next** — the first increment is approved but implementation has not started. Billing application authority and the remaining questions are still open.
**Updated:** 17 December 2026.
**Current record:** [E3 — Lease Amendments and Concessions](../extensions/E3-lease-amendments-and-concessions.md)
**Plain-language brief:** [E3 brief](e3-concessions-brief.md)
**Prior questions:** [15 December 2026 archive](archive/e3-concessions-2026-12-15/README.md)

This sheet records the answers submitted in the Outline E3 decision sheet on 17 December 2026. It preserves the earlier questions, the decision log and the dated source. Published records use account roles and generic examples; the live tenant name and personal names in the submitted example are not republished.

## What is already settled (do not re-ask)

- **E3 keeps its own design.** It is not folded into charge-lifecycle work. Plane `RHPDEV-118` (the fold question) was answered by the 7 October 2026 re-scope; its history is preserved.
- **The 2022 example** is the historical reference: tenants needed time to pay rent; RHP deferred for six months; Q3/Q4 2022 payments were conceded; a fifth half-year was added. The old label “deferral” does **not** establish that repayment was required. Q1a–d ask the decision maker for the facts.
- **The tenant sees the concession’s wording**, separate from the office’s internal reason. Internal shorthand never reaches a tenant page.
- **The expanded design scope is approved.** E3 covers all six contractual and financial capabilities: permanent rent modifications, temporary reductions, RHP assumption of NNN expenses, forgiveness of previously posted amounts, term extensions and deferral/repayment arrangements. Premises modifications are a linked dependency (WP7), not one of the six. The record uses the expanded working title; the registered title remains **E3 — Concessions**.
- **The approved first increment** is WP1 plus the staff-only, read-only prospective rent preview from WP2. No live billing. Implementation has not started.
- **The posted boundary is approved as a permanent principle.** Existing charged obligations are preserved, including unpaid charges. Exceptions use an explicit reviewed adjustment. A signed effective date is never silently shifted.
- **Authority** is an explicit per-account permission for the current owner and currently authorized manager accounts, not an automatic grant to every future Manager. Mandatory dual approval is not required for ordinary transcription. Recording does not confer authority to negotiate or sign. Billing application authority remains undecided.
- **This sheet records decisions; it implements nothing.** No concession/amendment/signature schema, general deferral schedule, general amendment flow, live billing application or e-signature has been built. The first increment is approved but not started. WP3 technical investigation is approved; its implementation requires later approval.

## How decisions are recorded

The four first-batch answers below are the recorded decisions, not engineering recommendations. Their date, source and role-based decision maker are in the decision log. A recommendation is not an answer; do not infer acceptance from a target date, this record or the discovery.

For later answers, record the decision, the decision maker, the date and the source (for example, a Plane comment or a note from the owner). If a decision requires the owner’s recollection, mark it for the owner and keep it separate from a manager’s product decision. Do not choose model classes, database fields or rounding algorithms in this sheet; those follow from the business decisions.

## Dependency map

| Dependency | Decision | Status |
| --- | --- | --- |
| **Gate A** | Q0 — scope home | **Recorded 17 Dec** — expanded scope approved for six capabilities; premises linked through WP7 |
| **Gate B** | First useful workflow (§§2, 3, 7) | **Recorded 17 Dec** — WP1 + staff-only read-only WP2 preview approved; WP3 investigation approved |
| **Gate C** | Posted boundary (§§3–4) | **Recorded 17 Dec** — preserve every charged obligation; explicit reviewed adjustment |
| **Gate D** | Authority (§§7–8) | **Recorded 17 Dec** — explicit per-account prepare/verify/record permissions; billing application still undecided |
| Later | WP3 component allocation method | Investigation approved; implementation requires later approval |
| Later, parked | Q1a–d / owner recollection and the work-specific questions below | Preserved; not a blocker for WP1 or the read-only WP2 portion |

## First batch — recorded answers

### Q0 — Scope home — approved

**Decision (17 December 2026).** E3 should encompass all six contractual and financial capabilities.

| Capability | Approved treatment |
| --- | --- |
| Permanent rent modifications | In scope — WP2 |
| Temporary reductions | In scope — WP2 |
| RHP assumption of NNN expenses | In scope — WP3; technical investigation only for now |
| Forgiveness of previously posted amounts | In scope — WP4 |
| Term extensions | In scope — WP5 |
| Deferral/repayment arrangements | In scope — WP6 |
| Premises modifications (for example, an additional room or a change in space) | Linked dependency — WP7; coordinate with Properties; not one of the six contractual/financial capabilities |

**What this changes.** The expanded design scope is approved. Implementation approvals remain separate: the first increment is WP1 plus the read-only WP2 preview; WP3 is investigation only; WP4–WP7 are not approved for implementation.

### §§2, 3 and 7 — First useful workflow — approved

**Decision (17 December 2026).** The approved first implementation increment is **WP1 plus the staff-only, read-only prospective rental preview from WP2**.

It will:

1. establish a verified record of an existing signed lease;
2. preserve original terms where evidence exists;
3. record an externally signed amendment;
4. attach the supporting document;
5. establish effective dates;
6. preview the resulting rental schedule;
7. identify affected and unsupported obligations;
8. preserve subsequent revisions; and
9. make **no changes to live billing**.

The interface must distinguish recording an agreement from applying it to billing. An agreement can be contractually effective while RHP cannot calculate or apply every component. If any part of a mixed agreement is unsupported — for example, a base-rent reduction alongside RHP absorbing property tax, a change in insurance responsibility and a CAM responsibility change — preserve the evidence, preview the supported base-rent component, flag the other components for review and never report the agreement as fully applied or silently omit them.

**Tax-only NNN.** It is needed before automated billing can be relied on for affected accounts, but it does not prevent WP1, the preview or adoption for unaffected accounts. WP3 may proceed with technical investigation and a proposed component-allocation methodology. WP3 implementation requires subsequent approval. No rate, share, vacancy, worksheet or allocator change is approved.

**No live billing.** No account has permission to apply this increment to billing. The staff-only preview is read-only and prospective.

### §§3–4 — Posted boundary — approved

**Decision (17 December 2026).** Approved as a permanent principle. Existing posted obligations remain preserved; exceptions require an explicit reviewed financial adjustment.

| Situation | Rule |
| --- | --- |
| Future uncharged obligations | Calculate applicable amended terms when supported |
| Charged, unpaid | Preserve and flag conflict |
| Partially paid | Preserve and require review |
| Fully paid | Preserve and require review |
| Covered by account credit | Preserve and require review |
| Settled account | Respect settlement restrictions |
| Retroactive reduction | Explicit reviewed adjustment |
| Signed effective date | Use exactly as the agreement states; never silently shift it |

### §§7–8 — Authority — approved with billing application open

**Decision (17 December 2026).** Explicit permission is associated with the current authorized owner and manager accounts — not automatically with every future Manager. Mandatory dual approval is not required for ordinary transcription.

| Action | Decision |
| --- | --- |
| Prepare, upload and review within existing permissions | The currently authorized owner and manager accounts |
| Verify an accurately transcribed agreement and record it | The currently authorized owner and manager accounts |
| Apply financial consequences to billing | Future approval; authority remains undecided; no one has this permission in this increment |
| Change another user's authority | Existing security rules |

Permission to record does not confer authority to negotiate or sign an agreement. The Owner badge alone is not authority; existing finance-access boundaries remain. Explicit permissions must be server-enforced.

## Parked with the work they affect

These questions are preserved from the 15 December question sheet. They are **not** in the first batch; answer them when the named work is taken up. Q1a–d require the owner’s historical recollection and must not be answered by inference from the old “deferral” label.

### Q1a–d — Reconstruct the 2022 example (ask the owner)

- **Q1a — What was conceded?** Was it the full Q3 and Q4 2022 rent for each tenant, part of it, or specific charges? Were any payments already received for those months?
- **Q1b — What did “deferred the lease for 6 months” mean?** Were the same rent charges left in place with later due dates, was rent not charged for six months, or was it a payment plan? Was any deferred amount collected later? If so, when and in what shape?
- **Q1c — What did the fifth half-year do?** Was it six months added to the end of the lease at the same rent/schedule? Was it the consideration for the concession? Was a new lease document or amendment signed, and did the term extension take effect at the end of the original term?
- **Q1d — What did the tenant receive in writing?** A letter, a revised lease, an invoice note, or a separate agreement?

**Affects.** WP6 (whether installments are needed at all) and the historical interpretation. **Do not reconstruct old bills.**

### 2. Record shape

Should a concession be **one agreement** that can carry all three effects (forgiveness + payment schedule + term extension), or separate linked actions — an adjustment, a repayment plan and a lease change — under one audit trail? What should staff open first when a tenant asks for help: an “Amend lease” record, or the individual rent/lease screens?

### 3. Scope of what can be conceded

- Can it cover rent only, or also NNN, unit-specific expense recoveries, manual charges and late fees?
- Is it limited to current/future rent, or can it reach already-posted months?
- Can it cover a full month only, or a partial amount? One-off, or a recurring standing reduction?
- Can one concession cover multiple tenants or units, or is it always tenant/lease-specific?
- For NNN, confirm whether fixed insurance versus calculated share, CAM responsibility and rollover dates must be part of the coverage; use verified terms, not memory alone.

### 4. Forgiveness mechanics

- Is forgiveness a **decrease adjustment against specific posted charges**, a credit on the account, or a changed amount on a future bill?
- If the tenant has already paid the charge, is the result a credit on account, a refund, or a reduction of future rent? What would “waive” mean, how is credit handled, and how is an external refund evidenced?
- Does forgiveness change the lease’s stated rent/rent schedule, or is it only a one-time ledger decision?
- Should the tenant-visible wording appear on the affected bill, in a separate notice, or both?
- A staff flag when a decrease affects paid funds: leave unresolved funds visible; existing held credit is not a disbursement system.

### 5. Deferral mechanics

- Does a deferral **move the due date of the existing charge**, create a **schedule of installments**, or suspend charging and resume later? This determines whether the original charge stays past due under the agreement.
- If installments, what are the start date, frequency, length and amount rules? Are missed installments late/defaulted? Are late fees charged on the deferred portion?
- Should the existing `RepaymentPlan`/`RepaymentInstallment` machinery be reused for E3, or must E3 have its own agreement/schedule because this is not starting debt?
- How should deferred amounts read to the tenant and staff: current, past due, upcoming, or “deferred by agreement”? What happens to the aging/AR reports?

### 6. Term extension mechanics

- What changes: the lease `end_date`, the rent schedule for the added period, the lease document, or all three?
- Does the extension use the same rent/step-ups/NNN/responsibilities as the original term, or new terms? Confirm additional-month rent and extra charges.
- What if the lease is already past its end, month-to-month, or has a renewal pending? What happens if the tenant leaves early or the account is settled? Is the agreement a renewal or an extension?
- Is the extension a condition of the concession (for example, only effective if the tenant signs), or an independent lease change?

### 7. Tenant agreement and evidence

- Is a concession a **staff-recorded decision**, a **tenant-accepted agreement**, or a **signed document**?
- Does the tenant need to accept/acknowledge it in the portal, or is staff entry the record of a paper agreement? Is a signature required?
- Where does the tenant-facing wording live (portal notice, statement line, document upload), and how is it kept separate from the internal reason?
- Confirm signed-evidence exceptions, supersession, cancellation and limits; keep private notes separate.

### 8. Authority, limits and audit

- Who can create/approve/change a concession: Owner only, Manager, or both? Does the answer differ by duration or amount?
- What limits, if any, should apply (months, percentage, dollar amount)? Is a second approval needed above a limit?
- What audit event and history should be visible, and who can see the internal reason versus the tenant wording?
- Flag any accounting treatment for appropriate review; do not assume a dollar threshold.

### Questions that can follow the core design

- **Default/cancellation:** if the tenant misses a deferred installment, does the concession accelerate, end, or revert? Can staff amend/cancel it after posting? What happens to the term extension if the tenancy ends early?
- **Partial months and move-out:** how do proration, mid-month changes, move-out close-out and ending a tenancy interact with an open concession?
- **Accounting:** does forgiveness/deferral need a GL/accounting posting, a revenue treatment, or a 1099/business-record effect, or is it a ledger-and-agreement decision only?
- **Multiple concessions:** can they overlap or stack, and what order wins if the rent changes or a new concession is granted?
- **Coverage:** additional recoveries, manual fees, partial months, multiple leases and overlapping amendments as those cases arise.

## Decision log

| Decision | Answer | Decision maker | Date | Source |
| --- | --- | --- | --- | --- |
| Q0 — Scope home | Approved — six contractual/financial capabilities; premises linked through WP7 | RHP owner/manager decision | 17 Dec 2026 | Outline E3 Decision Sheet answers |
| §§2, 3, 7 — First useful workflow | Approved — WP1 + staff-only read-only WP2 preview; WP3 investigation approved; no live billing | RHP owner/manager decision | 17 Dec 2026 | Outline E3 Decision Sheet answers |
| §§3–4 — Posted boundary | Approved as a permanent principle — preserve charged obligations; explicit reviewed adjustment | RHP owner/manager decision | 17 Dec 2026 | Outline E3 Decision Sheet answers |
| §§7–8 — Authority | Approved — explicit per-account prepare/verify/record for current owner and manager; no mandatory dual approval; billing application undecided | RHP owner/manager decision | 17 Dec 2026 | Outline E3 Decision Sheet answers |

Recorded from the Outline answers submitted on 17 December 2026. Published records use account-role labels and generic examples. Billing application authority is not recorded as approved.

## Remaining and future decisions

**No additional business decision blocks WP1 or the read-only portion of WP2 as scoped.**

| Open item | Status | Affects / prerequisite |
| --- | --- | --- |
| Billing application authority | Undecided | Needed before any terms are applied to billing; not needed for WP1 or the read-only preview because apply is absent |
| Legacy writer guard/lock or reconciliation | Transition design uses additive records, no live writes and drift flags; a hard lock/enforcement policy is not decided | Needed before billing application; not a blocker for WP1 or the preview under the additive design |
| WP3 component allocation method | Technical investigation and proposed methodology approved; no method or implementation approved | Needed before automated NNN-relief billing for affected accounts; not needed for WP1 or base-rent preview |
| Q1a–d and the parked questions below | Preserved, unanswered | Mainly WP4–WP7, historical interpretation, tenant wording/evidence, accounting and later work |
| Signed-evidence exceptions | Parked; first increment uses attached signed evidence; exceptions are not approved | Not a blocker for evidence-backed WP1/preview |
| [Lease Responsibilities (E24)](../extensions/E24-lease-responsibilities.md) | Separate future discovery only | Not part of E3 or its first increment |

## Source notes

- [E3 record](../extensions/E3-lease-amendments-and-concessions.md) — approved scope, findings, first increment, transition design, work packages and evidence.
- [Lease Responsibilities discovery](../extensions/E24-lease-responsibilities.md) — separate future extension; not part of E3.
- [E3 brief](e3-concessions-brief.md) — short reader summary.
- [ADR-017](../decisions/ADR-017-charge-lifecycle.md) — E3 keeps its own design.
- [Phase 4 record](../phases/phase-04-rent-ledger.md) — stale “may merge” sentence is reconciled there.
- [Tenancy workspace E3 boundary](tenancy-workspace.md) — E3 is Next for the approved first increment; no inferred chain.
- [15 December archive](archive/e3-concessions-2026-12-15/README.md) — prior discovery and original question wording.
- Plane `RHPDEV-106` — E3 mirror; `RHPDEV-118` — answered fold question, historical.
