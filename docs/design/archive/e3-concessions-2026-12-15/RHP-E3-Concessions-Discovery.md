# E3 — Concessions: discovery and architecture preparation (archived 15 December 2026)

**Archived historical proposal — not the current E3 record.** The current record is [E3 — Lease Amendments and Concessions](../../../extensions/E3-lease-amendments-and-concessions.md); current questions are in the [decision sheet](../../e3-concessions-decisions.md). Retained for design history; see the [archive note](README.md).

**For:** the UX design agent working on the Rent & Payments study  
**Prepared:** 15 December 2026  
**Status:** Discovery only. E3 is **Proposed**; no implementation, migration, financial behaviour change or production workflow is proposed for release by this document.  
**Baseline reviewed:** `rhp-e23` (`0e8634f` plus the uncommitted 12px property-card radius and docs changes).  
**Companion owner questions:** [RHP-E3-Concessions-Questions.md](RHP-E3-Concessions-Questions.md)

> This package proposes a bounded architecture for review. The new record names and field shapes below are proposals, not approved schema. The scope itself is wider than the current E3 record, so the first decision is whether all ten requested areas belong in E3.

## 1. Executive recommendation

E3 should be a **small, explicitly typed concession domain**, not a general contract engine and not a second ledger.

- **Contract changes** — permanent rent modifications, temporary reductions and term extensions — should be recorded as signed, effective-dated **lease amendments**, leaving the original lease, rent schedule, NNN rates and history intact.
- **Financial concessions** — forgiveness of posted obligations, deferred rent, and RHP absorption of a tenant's NNN share — should reuse the existing **append-only adjustment, payment-application, statement and accounting** machinery. Deferred rent needs a payment schedule, not a new debt mechanism.
- **NNN stays exactly where it is.** A property NNN worksheet and generated `NnnRate` remain the source of the NNN charge. RHP absorption is a downstream adjustment against the tenant's NNN charge, never a changed NNN rate, a zeroed share or a re-cut allocation.
- **Signed documentation** should use the existing Documents module (`ADDENDUM`, `document_date`, `tenant_visible`). RHP does not have e-signature; upload of the signed amendment plus staff attestation is the reusable path.
- **Phase 11 AutoPay is not built.** E3 must expose the facts AutoPay will need — effective contract rent, effective end date, and which obligations are currently eligible — but should not implement provider debits, authorization or notices.
- **The difficult parts are date-based agreement, deferred obligations and the rent/term read model**, not the money primitives. The existing ledger primitives are strong; the lease-term overlay is the main architectural decision.

The current E3 register names three things (forgiveness, a deferral plan and a term extension). This Design request adds permanent contractual rent modifications, temporary reductions and RHP NNN absorption. **Confirm that E3 is the home for all of them.**

## 2. What already exists

### 2.1 E3 record and Plane

- [E3 register §4](.worktrees/e23/docs/extensions.md) — **Proposed, re-scoped 2026-10-07**. The owner's 2022 example is the reference: tenants needed time to pay rent, RHP deferred for six months, Q3/Q4 payments were conceded, and a fifth half-year was added. E3 was re-scoped to forgiveness, a deferral plan and a term extension, and is **not** folded into the charge-lifecycle work.
- [ADR-017](.worktrees/e23/docs/decisions/ADR-017-charge-lifecycle.md) — records that E3 is bigger than the charge-lifecycle work and keeps its own design.
- Plane **RHPDEV-106** — the E3 mirror item; **Backlog**.
- Plane **RHPDEV-118** — “P4-E3 · Concessions — fold into the charge lifecycle?”; still shown as **In Progress**, but its question is answered by the re-scope and the owner's 2022 example. It can be closed.
- [Phase 4 record](.worktrees/e23/docs/phases/phase-04-rent-ledger.md) still contains a superseded sentence saying E3 may merge into the charge-lifecycle work. The E3 register and ADR-017 are authoritative; that sentence should be cleaned up when E3 opens.
- Plane **RHPDEV-102** — Phase 11; **Backlog**, not started. `P11-Q8` (AutoPay modes, cancellation, tenancy end, prior balances) is still awaiting an answer.

There is **no concession, lease-amendment or signature model** in the application today.

### 2.2 Financial invariants E3 must preserve

The existing ledger is deliberately narrow and already supplies most of what E3 needs:

- **Charges and payments are append-only.** `Charge` freezes financial fields and refuses deletion; a mistake is corrected by an adjustment naming the original charge or by a payment reversal ([ADR-008](.worktrees/e23/docs/decisions/ADR-008-rent-ledger.md), [ledger models](.worktrees/e23/apps/ledger/models.py)).
- **Adjustments are the ordinary reduction path.** A posted charge is reduced with `ChargeKind.ADJUSTMENT` (decrease, reason, pointer to its target). A starting credit can also be an `OPENING` decrease, but that is onboarding, not E3. An adjustment is posted through `post_charge` and absorbed into the target in the tenant statement ([ADR-011](.worktrees/e23/docs/decisions/ADR-011-tenant-statement.md)).
- **The adjustment reason is office-facing.** The tenant sees that a charge was adjusted and by how much; the free-text reason stays internal. E3 explicitly overrides that default: a concession has a separate tenant-facing wording field. There is currently no such field on an adjustment or a statement row.
- **No balance and no stored charge status.** Balances, due now, past due and overdue are derived from entries. A concession must add records or agreements, not a balance column.
- **Allocation is persisted `FundsApplication` rows.** Receipts allocate oldest-first to due obligations. Credits are applied by reviewed, reversible applications. A reducing adjustment settles its own charge; over-correction can leave a credit source. Payments, credits and adjustments are never represented as a new payment ([ADR-028](.worktrees/e23/docs/decisions/ADR-028-one-kernel.md), [held-credit design](.worktrees/e23/docs/design/held-credit-repayments.md)).
- **Repayment schedules already exist, but only for starting debt.** `RepaymentPlan`/`RepaymentInstallment` carry immutable, versioned monthly schedules with a tenant-facing explanation, a staff reason, a recorded agreement source, and installment-key coverage through `FundsApplication`. The forms and ledger labels call this **starting debt**; it is not a general rent-deferral plan ([finance reviews](.worktrees/e23/apps/ledger/finance_reviews.py), [repayment UI](.worktrees/e23/templates/components/repayment_details.html)).
- **Charges are raised on their due date, never ahead.** `P4-Q7` deleted the charging horizon. “Coming due” is a forecast from the lease, not a ledger row. This constrains a deferral agreed before a future rent charge exists.
- **Tenancy lifecycle is separate from the financial account.** `ended_on` records the actual stop while `end_date` stays the signed term; settlement locks the account but never rewrites occupancy ([ADR-020](.worktrees/e23/docs/decisions/ADR-020-tenancy-lifecycle.md)).
- **NNN is generated from the property worksheet.** A generated `NnnRate` is the source for a unit's NNN for the property period; a missing area/share is an explicit activation exception; an expired period stops NNN rather than carrying it forward silently; generated history snapshots area and RHP share ([ADR-047](.worktrees/e23/docs/decisions/ADR-047-nnn-source-lifecycle.md), [ADR-045](.worktrees/e23/docs/decisions/ADR-045-annual-nnn.md)). **Do not repair an absorption by changing a rate or the worksheet.**
- **Accounting is posted from the same events.** `post_charge` posts charges and adjustments; a decreasing adjustment reverses the original income account (4000 rent, 4100 NNN, 4200/4300 recoveries, 4900 other). The chart also has `write_off` → 5700 Bad debt, but no current service path calls that mapping ([accounting services](.worktrees/e23/apps/accounting/services.py), [chart seed](.worktrees/e23/apps/accounting/seed.py), [kernel events](.worktrees/e23/docs/kernel/events.md)).
- **Documents are already scoped and permission-checked.** `Document` has `ADDENDUM`, `document_date`, `tenant_visible`, a lease link and tenant-only visibility; files are served through permission-checked views. It has **no signature/e-signature fields** ([documents model](.worktrees/e23/apps/documents/models.py)).
- **There is no AutoPay implementation.** Phase 11 is optional for 2027 and not started. The tenant dashboard shows an “AutoPay — Future feature” card. The design inputs define two modes — unpaid eligible base rent, or unpaid eligible current invoice — and say older balances need separate authorization and pre-debit disclosure ([Phase 11](.worktrees/e23/docs/phases/phase-11-payment-integration.md), [UX December inputs](.worktrees/e23/docs/design/ux-december-2026.md)).

### 2.3 Contract terms today

- A lease has `monthly_rent`, a template (`FIXED`, `STEP_UP`, `NNN`, `STATED`), `start_date`, `end_date`, `ended_on`, `rent_due_day`, and optional `RentPeriod` rows. The original schedule can include generated periods and hand-entered periods.
- `rent_for(date)` reads the latest `RentPeriod`, falling back to `monthly_rent`. NNN uses `NnnRate`; generated rates are tied to a `PropertyNnnPeriod`.
- The lease edit form allows an active lease to change `monthly_rent`, `end_date` and the template; that path does not create an append-only `AuditEvent` (it logs an application message). Schedule changes (`add_rent_period`, `set_rent_period_amount`, `generate_rent_schedule`) are audited and lock already-charged periods. A fixed lease refuses `RentPeriod` rows entirely.
- Consequently, using today's direct edits to execute a permanent change or extension would **rewrite the signed term without a signed-amendment record**, and a fixed lease has no separate rent-period surface. These are the main reasons for an amendment record rather than relying on existing edit paths.
- The lease schedule template and current UI are in [_tenancy_schedule.html](.worktrees/e23/templates/management/_tenancy_schedule.html) and the schedule views in [leases/views.py](.worktrees/e23/apps/leases/views.py).

### 2.4 Reviews and tests already available

The evidence base includes:

- [Rent schedule / NNN tests](.worktrees/e23/tests/leases/test_lease_templates.py) — fixed/stepped/stated schedules, locked charged periods, NNN, charges.
- [Starting accounts tests](.worktrees/e23/tests/leases/test_starting_accounts.py) — fixed-vs-stated, starting-debt gates.
- [Held credit and repayment tests](.worktrees/e23/tests/ledger/test_held_credit_repayments.py) — credits, applications, installment schedules, immutability, correction versions, concurrency.
- [Charge lifecycle tests](.worktrees/e23/tests/ledger/test_charge_lifecycle.py) — adjustments, close-out, settled accounts, ending.
- [Financial clarity tests](.worktrees/e23/tests/ledger/test_financial_clarity.py) — statements, credit/paid distinction, adjustments.
- [Bill presentation tests](.worktrees/e23/tests/ledger/test_bill_presentation.py) — one bill, components, adjustments.
- [Accounting posting tests](.worktrees/e23/tests/accounting/test_posting.py) — charge/adjustment/receipt journals, AR control, idempotency.
- [AR aging tests](.worktrees/e23/tests/accounting/test_ar_aging.py) — plan installments versus original due dates, unknown aging.
- [NNN tests](.worktrees/e23/tests/properties/test_nnn.py) and [E23 audit regressions](.worktrees/e23/tests/properties/test_e23_audit_regressions.py) — generation, source lifecycle, snapshots, recovery popout.
- Last recorded full suite: **1629 passed, 5 skipped**; lint, `check` and `check-deploy` passed. This discovery has not changed that baseline.

## 3. Proposal by requested area

### 3.1 Permanent contractual rent modifications

**Proposed:** a signed, effective-dated lease amendment that sets a new base rent from a date; the original lease and rent schedule remain untouched; future rent charges use the amended rent; charges already posted stay as they are.

- The amendment must be typed and narrow (`PERMANENT_RENT`), not a block of arbitrary contract text.
- The effective date is a lease-term date. A permanent change should apply to rent due on/after it; it must never modify the already-charged ledger.
- If the amendment is signed after a rent due date has already been charged, the signed agreement cannot silently rewrite that charge. The owner must decide whether that is a concession adjustment, a correction, or an effective date that is not retroactive.
- The amendment should use a single effective-rent resolver that also answers “what is the contractual rent on this date?” for schedules, forecasts, statements, generation and (later) AutoPay. The original `monthly_rent`/`RentPeriod` data remains the contract of record; amended values are additional effective-dated records.
- A fixed lease can carry an amended rent without changing its template into a stepped/stated lease. A scheduled lease needs an explicit precedence rule: a permanent change supersedes the underlying schedule from its effective date; the owner must decide what happens to scheduled step-ups after that date (continue the rule, stop it, or require a new stated schedule).
- The existing direct active-lease edit path must not become the E3 path. Either guard those fields for executed amendments or route edits through the amendment workflow.
- **UX:** show original terms and the amendment separately, with effective date, signed document, tenant wording and status. Do not overwrite the original schedule visually.

### 3.2 Temporary rent reductions

**Proposed:** a signed, dated amendment with an effective-from and an end date (or an explicit restoring rent), applied on top of the underlying rent and automatically reverting when it ends. Original terms remain.

- It is a contractual reduction, not an adjustment to the ledger. Future charges in the interval are generated at the reduced amount; after the interval, the underlying rent returns.
- If a charge has already been raised for a period the signed amendment reaches, use a separate adjustment for that posted charge; do not rewrite the charge.
- NNN and the term end are untouched unless a separate amendment says otherwise.
- Overlap with a permanent change needs a rule: reject ambiguous overlap or split the interval at the permanent change date. Do not invent a precedence silently.
- A temporary reduction can affect AutoPay amount and notice; see §3.9.
- **Owner decisions:** rent only or other charges; full/partial month; recurring reductions; whether the temporary amount replaces or modulates a step-up.

### 3.3 Forgiveness of existing obligations

**Proposed:** reuse `create_adjustment` (`ChargeKind.ADJUSTMENT`, decrease, reason) against specific posted charges; do not delete or edit the original charge; link the adjustment to a concession record and show the tenant-facing wording separately.

- It applies to existing obligations. It does not change future rent unless a separate permanent/temporary amendment does.
- It can be full or partial. An adjustment must name its target and cannot itself be adjusted.
- If the tenant has already paid, reducing the charge releases coverage; the difference becomes available credit through existing `FundsApplication`/credit mechanics, not a new payment. There is **no general cash-refund workflow** in the current ledger; owner must decide whether credit is acceptable or a separate refund process is required.
- The current accounting path for an ordinary decreasing adjustment reverses the original income account. The chart has an unused `write_off` → 5700 Bad debt mapping. **Decide whether a forgiveness is a concession (reduce/reverse the relevant income) or a bad-debt write-off.** The answer affects the ledger-to-GL path; do not silently choose one.
- **UX:** the staff sees the original charge and the adjustment; the tenant sees the net and the separate concession wording, not the internal reason.

### 3.4 Deferred rent and subsequent repayment

**Proposed:** an agreement plus a payment schedule; the original rent charge remains, no new charge or payment is created, and the schedule determines when the deferred obligation is actually due. Reuse the existing installment/application pattern where possible.

The hard boundary is timing:

- **Already-posted rent:** the charge exists; an agreement can attach a schedule. Reuse `FundsApplication.installment_key` semantics so payments can cover specific installments. The existing `RepaymentPlan` is a working precedent but is currently tied to **starting-debt** charges and one charge per plan; do not silently widen its meaning.
- **Future, not-yet-charged rent:** RHP raises rent only on its due date (`P4-Q7`). A six-month deferral agreed before those charges exist cannot attach to rows that do not exist. Either (a) deferral is limited to already-posted charges, or (b) generation must consult an active agreement when the charge is raised. Both preserve “no charge ahead”; option (b) is the broader change and needs an explicit decision.
- **A deferral is not forgiveness.** The principal remains due under the agreed schedule. Decide whether the original charge's due date is retained as historical fact while the obligation is presented by installment, as the starting-debt plan does today; the tenant should not see a deferred amount as immediately past due.
- **Interest, late fees, acceleration and default:** none of these are in the current starting-debt plan. Decide whether E3 supports them. The simplest scope is no interest/no fee/no automatic acceleration, with a clear staff-reviewed change path.
- **Multiple charges:** the 2022 example could involve several months. A single agreement may need several schedules (one per covered charge), or a new multi-charge schedule. Starting with one schedule per charge grouped under one agreement reuses the existing obligation/installment model and avoids a simultaneous-application rewrite; confirm whether the office expects one combined payment schedule or per-charge schedules.
- **Reuse decision:** reuse the `RepaymentPlan` **pattern** (immutable plan, versioned installments, review, tenant explanation, staff reason) and `FundsApplication` installment keys; do not reuse the starting-debt labels, forms or assumptions without an explicit model decision. A new narrow `DeferralSchedule` is likely clearer than generalizing a solved starting-debt feature.
- **AutoPay:** deferred installments should not be debited by ordinary rent AutoPay; see §3.9.

### 3.5 RHP absorption of tenant NNN obligations

**Proposed:** a downstream decreasing adjustment against the tenant's NNN charge, linked to the concession and with a reason such as “RHP absorbs this NNN charge.” The property NNN worksheet, generated `NnnRate`, allocation and snapshot stay untouched.

- The tenant's NNN charge is normally created from the generated rate. The adjustment reduces its net; the tenant statement shows the net and the agreed wording.
- RHP's vacancy share is the worksheet's RHP residual. Absorbing an occupied tenant's share is a separate RHP concession, not a vacancy reallocation and not a new share.
- ADR-047's generated history must remain stable: no area, share or RHP residual changes because of a tenant absorption.
- Accounting currently posts the reducing adjustment against NNN recovery income (4100). Decide whether RHP wants separate reporting/classification of absorbed NNN; do not invent a new NNN allocation or property-level rate.
- **UX:** show the standard NNN bill plus the absorption as an adjustment; the tenant should see the agreed NNN concession wording, not internal allocation details.

### 3.6 Signed amendment documentation and effective dates

**Proposed:** link each amendment/agreement to an existing `Document` (category `ADDENDUM`, `document_date`, `tenant_visible` when appropriate); record the effective date separately on the amendment/agreement; require a staff attestation of signature; do not build an e-signature service.

- The Documents model covers upload, property/lease/tenant scope, tenant visibility and permission-checked downloads. It has no signature fields.
- A signed PDF may be uploaded and linked; the amendment's `signed_on` can be staff-attested. If a legally verified e-signature, audit certificate or multi-party workflow is required, that is a separate decision and not part of this discovery.
- Effective date is a term date, not the upload date. A future effective date schedules the contractual change; a past effective date must not recalculate posted charges. Charges already raised are corrected only through the adjustment/payment path.
- Decide whether an amendment can be **executed/effective without an attached signed document**. The safe default is: drafts can exist without one; executed status requires it.
- The original signed lease and each amendment/agreement stay linked to the same tenancy. Tenant-visible documents must not expose staff notes or internal reasons.

### 3.7 Preservation of original contractual schedules and financial history

**Proposed:** original lease terms, rent periods, NNN rates, charges and payments remain untouched; amendments and concessions are new, append-only records; the effective schedule is a read projection over the original plus executed amendments.

- Do not use the active lease form's direct `monthly_rent`/`end_date` edits for E3 changes, and do not overwrite `RentPeriod`/`NnnRate` to represent a concession. The current active-lease form can change those fields without an append-only audit event; that is a preservation risk.
- A term extension must not rewrite `Lease.end_date` as the only truth. The original end date must remain available and visible; an effective end date is a derived reading. That is a cross-cutting change because current charge generation, “coming due”, occupancy/current checks and UI use `end_date`.
- A temporary reduction needs an explicit interval; an unexecuted or expired interval must not alter the schedule. A permanent change needs a chain of executed events with no ambiguous overlap.
- Corrections are new executed amendments or adjustment rows; historical agreements/documents/charges are not edited or deleted.
- No automatic reconstruction of the 2022 example or any past concession. The owner enters historical records only if they decide to.

### 3.8 Integration with charges, allocation, credits, statements and accounting

| Area | Existing behaviour to preserve | E3 implication |
| --- | --- | --- |
| Charges | Append-only; rent/NNN/recovery charged on due date; no charges ahead of due | Contract changes affect future generation; posted charges are corrected only by adjustments |
| Payment allocation | Persisted `FundsApplication`; oldest-first for receipts; credits are separate | Deferred installments use installment-key coverage; no second allocation engine; no payment for forgiveness |
| Credits | Credits held until applied; applications reversible; no cash refund path | Paid-charge forgiveness releases coverage and may produce a credit; decide credit vs refund; do not book a new receipt |
| Statements | Adjustments absorbed into the charge; paid vs credited kept distinct; internal reason hidden | Tenant needs a separate concession wording/notice; the current statement has no concession-note field |
| Accounting | `post_charge` posts charge/adjustment to mapped accounts; AR control; idempotent source keys | Reuse existing posting; decide concession vs bad-debt classification and NNN absorption reporting; no GL posting solely for a deferral schedule |
| Aging | Installment plans use installment dates; unknown aging is explicit | Deferred obligations must not appear as immediate past due; need schedule-aware read |
| Audit | Append-only `AuditEvent` from services | New agreement/amendment actions must audit; do not rely on logs or overwritten fields |
| NNN | Worksheet/rate source of truth; generated snapshots | No NNN rate/edit in E3; absorption is adjustment |

The E3 design must not introduce a second balance, a second allocation engine or a second payment record.

### 3.9 Phase 11 AutoPay implications

AutoPay is not implemented and Phase 11 is optional for 2027. The E3 work should define the **eligibility and effective-term contract** AutoPay will consume later; no provider integration is in scope.

- **Two modes already proposed:** unpaid eligible base rent, or unpaid eligible current invoice. E3 should expose both through one eligibility projection.
- **Permanent change:** base-rent AutoPay uses the effective amended rent from its effective date. Any change to the amount or date needs the pre-debit notice/disclosure in the Phase 11 design.
- **Temporary reduction:** the eligible rent is the reduced amount during the interval and reverts automatically. AutoPay must not retain a stale “normal” amount through the interval or debit at the old amount after it ends.
- **Forgiveness:** an adjusted current invoice must not be debited for the forgiven portion. If a debit/payment already happened, the result is a credit/receipt correction, not an edit of the payment or charge.
- **Deferral:** ordinary AutoPay must exclude deferred rent and deferred installments. Collecting installments requires separate authorization or a separate arrangement; do not treat them as current rent. This mirrors the existing Phase 11 rule that older balances need separate authorization.
- **Term extension:** AutoPay's end date and cancellation boundary must use the effective end date, not the original term. An extension changes the schedule of future debits; an early move-out still stops them.
- **NNN absorption:** current-invoice mode uses the net adjusted current invoice, so an absorbed NNN charge is excluded; base-rent mode is unaffected.
- **Race/notice:** if a concession is executed after the pre-debit projection but before the debit, the provider process must use the latest effective contract/ledger projection or cancel and re-notify. This is a Phase 11 implementation rule, not an E3 provider feature.

No “AutoPay” field or provider API should be added during E3 discovery.

### 3.10 Existing capabilities to reuse

| Capability | Current role | E3 reuse |
| --- | --- | --- |
| `Charge` + `create_adjustment` | Dated, reasoned corrections; ordinary reduction path; immutable charges (starting `OPENING` credits are separate) | **Direct reuse** for forgiveness and RHP NNN absorption; link to the concession record |
| `FundsApplication`, payments, credits | Persisted allocation, installment keys, reversible credit application | **Direct reuse**; paid-charge forgiveness may release applications into a credit |
| `RepaymentPlan` / `RepaymentInstallment` | Immutable, versioned starting-debt schedules | **Pattern/mechanics**; currently starting-debt-only and one charge per plan. Do not silently generalize it |
| `RentPeriod` / `monthly_rent` | Original and stated rent schedule | **Read as original contract**; do not mutate for E3 changes; a bounded effective overlay is likely needed |
| `NnnRate` / `PropertyNnnPeriod` | Generated NNN source, allocation, snapshots | **Do not change** for E3; use adjustments for absorption |
| `Document`, `DocumentCategory.ADDENDUM` | Scoped files, tenant visibility, permission-checked downloads | **Direct reuse** for signed amendment/agreement evidence; no e-sign |
| `post_charge` / accounting mapping | Charge/adjustment journals, AR control, idempotency | **Direct reuse**; decide accounting classification for concession/write-off |
| `build_ledger`, statements, aging | One derivation of due/past due/credits/statements | **Direct reuse**; add settlement-aware obligations and tenant wording display |
| `AuditEvent` | Append-only service audit | **Direct reuse** for new agreement/amendment actions |
| Existing lease schedule screens/forms | Schedule display, manual periods, NNN staging | Reuse display/summary patterns; do not use direct mutation as the E3 write path |
| AutoPay | Not built; Phase 11 inputs only | **Not reusable yet**; expose eligibility later |

**Not to reuse:** the active lease form as an amendment writer; the NNN rate as a zeroing mechanism; a new payment/charge kind for ordinary forgiveness; a second ledger; a generic terms/clause/JSON engine; e-sign infrastructure; automatic interest or late-fee logic.

## 4. Recommended bounded records (for review)

The smallest shape that appears to satisfy all ten requests without a general contract engine:

1. **`LeaseAmendment`** — an immutable executed contract-change record for one of:
   - `PERMANENT_RENT`: `effective_from`, new base rent amount;
   - `TEMPORARY_REDUCTION`: `effective_from`, `effective_to` (or explicit restore date), reduced amount;
   - `TERM_EXTENSION`: `effective_from`, new effective end date.
   - Common: lease, signed document, signed date, tenant wording, internal reason, created/audited metadata, optional link to a concession agreement.
   - It does not carry arbitrary clauses, formulas, templates, or a general terms payload.
2. **`ConcessionAgreement`** — the staff/tenant-facing anchor for a financial accommodation, optionally linked to a `LeaseAmendment` and/or signed document. It carries the agreed date, effective date, tenant wording, internal reason, and status; its children are:
   - links to **existing charge adjustment rows** for forgiveness and NNN absorption; and
   - a **deferral schedule** (and installments) for deferred rent. The schedule should use the same obligation/installment semantics as the starting-debt plan; whether its tables are new or a narrowly extended plan is an owner/architecture decision.

A single 2022-style negotiation can therefore be one `ConcessionAgreement` that references a signed amendment (rent reduction/extension) and the resulting adjustments and schedule. A standalone permanent rent modification can be a `LeaseAmendment` without a financial agreement.

**One effective-term resolver** should answer `effective_rent(date)` and `effective_end_date` from the original contract plus executed amendments. That resolver belongs in the lease domain and must be used by rent generation, NNN generation (for term boundaries), forecasts, statements and the future AutoPay eligibility. It is not a new ledger or accounting engine.

**Read surfaces should show both truths:** the original signed schedule and the effective amended schedule, with the amendment and signed document. The original must not be visually replaced or hidden.

## 5. Architecture alternatives considered

| Option | Verdict | Reason |
| --- | --- | --- |
| Use current direct lease edits and `RentPeriod`/`NnnRate` mutation | **Reject** | Rewrites signed terms; no signed-amendment record; active lease edits have no append-only audit event; fixed leases cannot take periods; extension impossible without changing the signed `end_date` |
| Reuse starting-debt `RepaymentPlan` for all deferral without changes | **Not yet** | It works per charge for opening debt; labels/forms/assumptions are starting-debt specific; 6-month/multi-charge deferral needs grouping or a new bounded schedule |
| Zero or recalculate NNN rates to absorb a tenant share | **Reject** | Violates ADR-047/source lifecycle and the NNN allocation; use downstream adjustments |
| Add a generic contract/terms/template engine | **Reject** | Scope creep, audit/security burden, duplicates rent/NNN/ledger rules; the requested changes are few and typed |
| Add new ledger/payment/balance models for E3 | **Reject** | Existing append-only entries and derived balances already cover it |
| Use e-signature workflow | **Out of scope** | No e-sign exists; upload signed `ADDENDUM` and staff attestation covers the current need unless the owner requires more |

## 6. Outstanding business decisions

The companion [question sheet](RHP-E3-Concessions-Questions.md) holds the business questions. The architecture adds these decisions:

1. **Scope home:** does E3 now cover permanent rent modifications, temporary reductions and RHP NNN absorption, or are any a separate extension/phase? The current E3 register names only forgiveness, deferral and term extension.
2. **2022 mechanics:** which rent was forgiven versus deferred; what the six-month deferral did; what the fifth half-year changed; what the tenant signed. Without this, the deferral model is speculative.
3. **Original vs effective terms:** confirm that original lease schedules and end date must never be overwritten, and that an effective overlay is acceptable even though it changes lease-term read paths.
4. **Agreement granularity:** one concession agreement containing contract amendments, adjustments and deferral schedules; or only separate typed records? How are multiple covered charges grouped?
5. **Rent rule interaction:** if a permanent modification lands on a step-up lease, does the step-up rule continue from the new rent, stop, or require a new stated schedule? How does a temporary reduction interact with a step-up?
6. **Deferral timing and aging:** defer only already-posted charges, or also future uncharged rent? Is a deferred charge shown as “not due” under its installment schedule? Was the original due date preserved? Any interest, fees, acceleration or default?
7. **Forgiveness classification:** concession/contra-revenue via the current adjustment route, or bad-debt write-off via the currently unused 5700 mapping? What happens if the tenant already paid—credit or cash refund? Is a refund workflow out of scope?
8. **NNN absorption reporting/accounting:** use the existing NNN adjustment path; does RHP want separate reporting/classification for absorbed NNN? Confirm that no NNN rate/worksheet change is permitted.
9. **Signatures and approval:** is an uploaded signed addendum sufficient? Who may execute: Owner only, Manager, both with limits? Is tenant acknowledgment or a portal acceptance required? What is recorded as the signed date?
10. **Direct edit guard:** should the existing active-lease edit of `monthly_rent`/`end_date` be blocked or routed through amendments once E3 lands?
11. **AutoPay:** should ordinary AutoPay ever collect deferred installments, or require separate authorization? Confirm P11-Q8 and the two modes. No provider work is authorized.
12. **Term extension terms:** what rent/NNN schedule applies during the added term; does an extension interact with renewal, early move-out or a signed lease replacement?
13. **Historical backfill:** do not reconstruct the 2022 event automatically; confirm whether the owner wants any historical entry.

## 7. Implementation risks and mitigations

| Risk | Impact | Proposed mitigation |
| --- | --- | --- |
| Effective rent/end-date resolver spreads through generation, forecasts, NNN boundaries, statements, close-out, AutoPay | High; silent wrong charges or wrong term | One resolver/service; exhaustive date-boundary tests; use original-plus-amendment read model; no direct field edits |
| Active lease edits and `RentPeriod` mutations bypass the amendment record | High; history rewritten | Guard or retire direct edit paths for E3 changes; require amendments; lock tests |
| Overlapping permanent/temporary amendments | Medium; ambiguous billing | Reject ambiguous overlaps; define precedence; use effective-dated chain; tests |
| Deferral before the charge exists conflicts with “no charge ahead” | High; cannot schedule rows that do not exist | Decide posted-only vs generation hook; do not create charges ahead; test at due date |
| Widening `RepaymentPlan` changes starting-debt semantics | High; accounting/credit regressions | Keep starting-debt behavior pinned; use a narrow deferral record or explicit plan kind with separate labels/tests |
| Paid-charge forgiveness produces credit but no cash refund | Medium/high; GL/tenant expectation | Reuse credit application; decide refund path; audit 2400 vs AR treatment; tenant wording |
| NNN absorption misread as allocation/rate change | High; property accounting/reporting | Adjustment only; preserve worksheet/rate snapshot; separate reporting label |
| Forgiveness classification vs bad debt | Medium/high; income/expense reporting | Explicit owner/accounting decision; map to existing income or 5700; do not silently choose |
| Signed documents without e-sign | Medium; legal evidence | Upload signed addendum + staff attestation; no automatic signature claims; tenant visibility review |
| Tenant-facing wording vs internal notes | Medium; privacy/trust | Separate fields; tenant view only approved wording; tests for leakage |
| AutoPay debits stale/deferred/forgiven amounts | High; real-money risk | Eligibility projection, effective dates, exclusions, separate authorization, pre-debit notice; no provider work in E3 |
| Query growth from amendment/agreement lookups | Medium; E23 performance gains lost | Prefetch/tests modeled on E23 audit/performance tests |
| Scope creep into contract engine/e-sign/AutoPay | High; delivery drag | Reject generic terms/templates; keep records typed; Phase 11 separate |

## 8. Proposed acceptance scenarios

These are discovery acceptance scenarios, not approved test cases. They illustrate the invariants the architecture must preserve.

| # | Scenario | Expected outcome |
| --- | --- | --- |
| AC-1 | **Permanent rent modification.** $2,000/month lease; signed amendment effective 1 Jul sets $2,150. June rent already posted. | June charge remains $2,000; July and later charges use $2,150; original schedule and amendment both visible; no charge/adjustment rewrites June; the new charge posts rent income at the new amount. |
| AC-2 | **Temporary reduction.** $2,000/month; temporary amendment to $1,700 for Aug–Oct, returning to $2,000 in Nov. | Aug–Oct charges are $1,700, Nov is $2,000; NNN, end date and original schedule are unchanged; AutoPay eligible rent follows the interval; no new charge kind. |
| AC-3 | **Forgiveness of an unpaid charge.** $2,000 charge, $500 paid; $600 forgiven as a concession. | Adjustment reduces the charge to $1,400; paid remains $500; remaining is $900; original charge and adjustment both remain; no deleted charge; tenant wording is separate from staff reason. |
| AC-4 | **Forgiveness after payment.** $2,000 charge paid in full; $600 forgiven. | Adjustment creates a $600 credit available through existing credit application; no new Payment; statement distinguishes paid and credited; cash refund is explicitly a separate decision/workflow. |
| AC-5 | **Deferral of posted rent.** $2,000 rent due 1 Jul; agreement schedules four installments. | Original charge remains; obligation is presented on the agreed schedule; no duplicate charge or payment; payments use installment coverage oldest-first; no immediate past-due misread for the deferred period. |
| AC-6 | **Pre-due deferral.** Agreement signed before July rent is raised; no charge exists yet. | If owner approves pre-due deferral, July charge is raised on its due date and immediately governed by the schedule; no charge is raised ahead. If owner limits deferral to posted charges, this scenario is explicitly refused with a clear reason. |
| AC-7 | **RHP absorbs NNN.** July NNN charge is $400; RHP absorbs it. | Adjustment reduces the NNN charge to $0 net; `NnnRate`, property worksheet, allocation and RHP share are unchanged; tenant sees the agreed NNN wording; NNN income/reporting reflects the absorption. |
| AC-8 | **Term extension.** Original end 31 Dec; signed amendment extends to 30 Jun. | Original end remains on record; effective end is 30 Jun; rent/NNN charges continue through the extended period under the chosen rent rule; no restart of tenancy; AutoPay end boundary follows effective end. |
| AC-9 | **Signed document/effective date.** Amendment signed 25 Jun, effective 1 Jul, uploaded 2 Jul. | No rent change for June; July uses the new terms; signed document linked and tenant-visible where approved; staff reason remains internal; effective/signed/upload dates are distinct. |
| AC-10 | **History preservation.** After AC-1–AC-9, inspect original contract, schedule and ledger. | Original lease/schedule/NNN/charges/payments are unchanged; amendments, agreements, adjustments and schedules are additive; no production path deletes or overwrites originals. |
| AC-11 | **Allocation, credits, statements, accounting.** Pay a bill after a forgiveness/absorption; apply a credit. | Allocation remains oldest-first; no double count; statement shows net/paid/credited; GL posts follow current charge/adjustment paths and AR control ties; no new balance column. |
| AC-12 | **AutoPay eligibility.** Permanent and temporary changes, forgiveness, absorption and deferral coexist; both AutoPay modes considered. | Base-rent mode uses effective contractual rent; current-invoice mode uses net eligible charges; deferred obligations and older balances are excluded unless separately authorized; notices recalc; no provider implementation in this discovery. |

**Cross-cutting acceptance criteria:**

- Charges/payments never edited or deleted; no new ledger balance; no second allocation engine.
- NNN worksheet, generated rates, allocation and snapshots unchanged by E3.
- No charge ahead of its due date; no retroactive recalculation of posted charges.
- Authorized staff actions only; audit events for amendments, agreements, adjustments and executions.
- Tenant sees approved wording and signed document where visible; no internal reason leakage.
- Original contract/schedule and signed documents remain retrievable.
- No generic contract/terms/template engine, e-signature, interest or AutoPay provider work.

## 9. Future implementation sequence (not authorized)

1. Owner confirms scope and answers the decision register; update E3 record (including the stale phase-4 sentence) and record an ADR.
2. Design the bounded amendment/concession records, effective-term resolver and document links; decide deferral table shape.
3. Add read-only effective schedule/original schedule surfaces and regression tests before any writer.
4. Add executed permanent/temporary/extension amendments before-due; guard direct lease edit paths.
5. Add forgiveness and NNN absorption via adjustments and concession links; decide accounting classification.
6. Add deferral schedule and settlement-aware obligations/statements; decide posted-only vs pre-due.
7. Add AutoPay eligibility contract only when Phase 11 and P11-Q8 are decided.
8. Run full gates and screens; preserve current 1629-test baseline.

No migration, model, service, template or production workflow is authorized by this discovery.

## 10. UX design handoff

The design study should assume these boundaries and may shape the surfaces:

- **Lease tab / Rent schedule:** show the original signed schedule and effective amendments; signed amendment document, effective/signed dates, tenant wording and status.
- **Rent & Payments:** concessions are staff actions on the tenancy's account, not a separate ledger. Forgiveness/NNN absorption appear as adjustments; deferral appears as an agreed payment schedule with installment dates and coverage; no immediate past-due misread.
- **Tenant statement:** show net adjusted charges and approved concession wording; signed amendment documents; no internal reason. A deferral schedule should read as an agreement, not as a new set of charges.
- **Documents:** signed amendment/agreement is an addendum linked to the lease; staff-only evidence and tenant visibility must be explicit.
- **History:** show who recorded/executed the amendment/agreement, effective date, signed document, and every resulting adjustment; append-only.
- **AutoPay (future):** show eligibility/exclusions/per-debit amount, not a provider UI. Do not imply AutoPay exists today.
- **No UX for:** general clause/terms templates, e-signature ceremony, automatic interest/fees, a second ledger, or an AutoPay provider.

**Design questions to settle with the owner:** where a concession is initiated (Lease vs Rent & Payments vs both); how original versus amended terms are shown side by side; how a deferred bill should read (schedule versus past due); how tenant wording is approved and displayed; how authorization limits are represented; and how the 2022 example should look in the history.

## 11. Source links

- [E3 register §4](.worktrees/e23/docs/extensions.md)
- [E3 owner question sheet](RHP-E3-Concessions-Questions.md)
- [ADR-008 — rent ledger](.worktrees/e23/docs/decisions/ADR-008-rent-ledger.md)
- [ADR-011 — tenant statement](.worktrees/e23/docs/decisions/ADR-011-tenant-statement.md)
- [ADR-012 — owed now and coming due](.worktrees/e23/docs/decisions/ADR-012-owed-now-and-coming-due.md)
- [ADR-017 — charge lifecycle](.worktrees/e23/docs/decisions/ADR-017-charge-lifecycle.md)
- [ADR-020 — tenancy lifecycle](.worktrees/e23/docs/decisions/ADR-020-tenancy-lifecycle.md)
- [ADR-028 — one kernel](.worktrees/e23/docs/decisions/ADR-028-one-kernel.md)
- [ADR-031 — move-out settlement](.worktrees/e23/docs/decisions/ADR-031-move-out-settlement.md)
- [ADR-045 — annual NNN](.worktrees/e23/docs/decisions/ADR-045-annual-nnn.md)
- [ADR-047 — NNN source lifecycle](.worktrees/e23/docs/decisions/ADR-047-nnn-source-lifecycle.md)
- [Phase 4 — rent ledger](.worktrees/e23/docs/phases/phase-04-rent-ledger.md)
- [Phase 11 — payment integration](.worktrees/e23/docs/phases/phase-11-payment-integration.md)
- [Held credit and dated repayments](.worktrees/e23/docs/design/held-credit-repayments.md)
- [Tenancy workspace](.worktrees/e23/docs/design/tenancy-workspace.md)
- [Financial clarity implementation](.worktrees/e23/docs/design/financial-implementation.md)
- [Kernel event matrix](.worktrees/e23/docs/kernel/events.md)
- [Ledger models](.worktrees/e23/apps/ledger/models.py) · [ledger services](.worktrees/e23/apps/ledger/services.py) · [applications](.worktrees/e23/apps/ledger/applications.py) · [repayment reviews](.worktrees/e23/apps/ledger/finance_reviews.py)
- [Lease models](.worktrees/e23/apps/leases/models.py) · [lease services](.worktrees/e23/apps/leases/services.py) · [lease forms](.worktrees/e23/apps/leases/forms.py)
- [Accounting services](.worktrees/e23/apps/accounting/services.py) · [chart seed](.worktrees/e23/apps/accounting/seed.py)
- [Documents model](.worktrees/e23/apps/documents/models.py)
- Relevant regression tests listed in §2.4.

**Plane:** RHPDEV-106 (E3, Backlog), RHPDEV-118 (fold question, answered; still In Progress), RHPDEV-102 (Phase 11, Backlog), RHPDEV-95 (Phase 4, Done).
