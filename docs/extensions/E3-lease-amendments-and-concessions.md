# E3 — Lease Amendments and Concessions (approved scope; registered as E3 — Concessions)

**Status:** Next — first increment approved 17 December 2026; implementation not started. WP3 technical investigation is approved; WP3 implementation requires later approval.
**Registered title:** **E3 — Concessions** (`P4-E3`). This record uses the expanded working title **E3 — Lease Amendments and Concessions**; the register name is unchanged.
**Approved scope (17 December 2026):** all six contractual and financial capabilities — permanent rent changes, temporary rent reductions, RHP assumption of NNN expenses, forgiveness, term extensions and deferrals. Premises modifications are a linked dependency (WP7).
**Approved first increment:** WP1 plus the staff-only, read-only prospective rent preview from WP2. No live billing changes.
**Decision sheet:** [e3-concessions-decisions.md](../design/e3-concessions-decisions.md)
**Plane:** [RHPDEV-106 — E3](http://10.60.0.227:8080/rhp/browse/RHPDEV-106/)
**Plain-language brief:** [e3-concessions-brief.md](../design/e3-concessions-brief.md)
**Prior discovery:** [15 December 2026 archive](../design/archive/e3-concessions-2026-12-15/README.md)
**Workflow baseline:** the E3 decisions were recorded on the `rhp-e3` documentation branch from `rhp-e23@cbbbb33` and are now in `main` with the E23 design.
**Assignment:** decision record and documentation, 17 December 2026. This pass implements nothing. The first increment and WP3 technical investigation are approved scope, not started work.

> This record preserves the existing E3 identifier and history and records the decisions made on 17 December 2026. It is not an implementation specification. Recommendations were not answers; the recorded answers in the [decision sheet](../design/e3-concessions-decisions.md) are the decisions. The 2022 example and tenant-wording decision are preserved.

## 1. Approved scope and decision history

The register and [ADR-017](../decisions/ADR-017-charge-lifecycle.md) already settle these points:

- E3 is its own design; it is not folded into the charge-lifecycle work. The old fold question in Plane `RHPDEV-118` is answered by the 7 October 2026 re-scope and remains preserved as history.
- The owner's 2022 example is the reference case: several tenants needed time to pay rent; RHP deferred for six months, Q3/Q4 2022 payments were conceded and a fifth half-year was added.
- The originally recorded E3 scope was **forgiveness**, a **deferral plan** and a **term extension**. The approved expansion adds the other capabilities listed at the top of this record; the original history is not erased.
- The tenant sees the concession's wording. That wording is separate from the office's internal reason; office shorthand never reaches a tenant page.
- Forgiveness is ordinarily a dated adjustment against a specific charge with a reason; the original charge remains. There is no general concession/amendment agreement, deferral schedule, term-extension record or signature model.
- The older “deferral” label does **not** by itself establish that the historical amount was repayable. Q1a–d ask the decision maker to establish what happened.

The **17 December 2026 decisions** now record:

- **Scope.** The expanded design scope is approved: all six contractual and financial capabilities above. Premises modifications remain a linked dependency through WP7; they are not one of the six.
- **First increment.** WP1 plus the staff-only, read-only prospective rent preview from WP2 is approved. No live billing.
- **Posted boundary.** Everything already charged — including an unpaid charge — is preserved. An exception is an explicit reviewed financial adjustment; a signed effective date is never silently shifted.
- **Authority.** The current owner and the currently authorized manager accounts have explicit permission to prepare, upload, review within their existing permissions, verify an accurately transcribed signed agreement and record it. Permission is per account, not automatic for every future Manager. Mandatory dual approval is not required for ordinary transcription.
- **Billing application.** Authority to apply changes to billing remains undecided. No account receives apply permission in this increment.
- **WP3.** Technical investigation and a proposed component-allocation methodology may proceed. WP3 implementation requires subsequent approval.

The registered and Plane title remains **E3 — Concessions**; the expanded working title in this record is not a separate title approval. The [decision sheet](../design/e3-concessions-decisions.md) records the decisions, date, source and remaining questions.

## 2. Approved direction from the discovery

The 16 December 2026 discovery supplied the direction now approved for scope and the first increment. The following remain design and later-work direction, not completed behavior:

- a staff **Amend lease** action for an externally signed clarification or negotiated change, retaining its signed evidence and showing current terms, the next change and the affected bills;
- a read-only prospective comparison against the original schedule before connecting any confirmed terms to billing;
- a clear separation between unverified/draft material and terms that affect bills; unsupported parts of a mixed agreement stay evidenced and flagged, never reported as “fully applied”;
- the work packages, acceptance examples and tests below, with no dates or per-package Plane tickets.

Physical space remains a Properties concern; E3 would link to it. NNN remains the E23 property annual source; E3 does not change NNN rates, shares, vacancy, allocator or worksheet allocation.

**Explicitly outside this increment:** live amendment billing, general deferral, automated refunds, AutoPay, lease-document generation, a new responsibility management system, marketing, screening, a replacement ledger, a historical restoration project, or a discrepancy centre. Ordinary drafts, limited audited transcription repairs and existing posted-transaction corrections remain the existing routes. The separate [Lease Responsibilities](E24-lease-responsibilities.md) extension is discussed in section 9.

## Working principles for the design

- Record a decision once. Generate repeated dates, month numbers, amounts and totals from confirmed inputs. Treat inconsistencies in old documents as likely transcription or calculation issues; flag material differences for human confirmation. Never infer a concession, debt, deliberate rounding strategy or intent from a discrepancy.
- A difference from a prior schedule is a comparison, not proof of lost income, debt or intent. Keep internal negotiation reasons, comparative reductions, business impact and personal circumstances private; no moral framing or loyalty metrics.
- One signed agreement may change several things (rent, expense responsibility, space, term). Support the supported effects together; show unsupported parts and their evidence rather than declaring the whole agreement applied.
- An unusually negotiated schedule is not a template for future agreements; do not encode one as a rule. Future step-ups in an added term require confirmed terms.
- Use signed evidence where it exists; do not invent a baseline, an effective date or a responsibility that is not there. Keep published records free of personal names and live tenant examples; describe people by their account roles and use invented examples.

## 3. Evidence reviewed

This record was updated on 17 December 2026 from the repository at `rhp-e3` (based on the E23 working state), Plane, Outline and the recorded decisions. Key sources:

- [Master specification](../harness/master-spec.md), [roadmap](../roadmap.md), [extensions register](../extensions.md), [Phase 3](../phases/phase-03-lease-management.md) and [Phase 4](../phases/phase-04-rent-ledger.md) records.
- ADR-008, ADR-011–014, ADR-016, ADR-017, ADR-020, ADR-022, ADR-027, ADR-028, ADR-031, ADR-044, ADR-045 and ADR-047; current E23 NNN records and the tenancy workspace design.
- `apps/leases/models.py`, `forms.py`, `services.py`, `admin.py`; `apps/ledger/models.py`, `services.py`, `applications.py`; `apps/properties/models.py`, `nnn.py`; `apps/documents/models.py`; the relevant tests.
- Plane `RHPDEV-106` (E3 mirror) and `RHPDEV-118` (fold question, answered 7 October 2026; history preserved).
- The [E3 decision sheet](../design/e3-concessions-decisions.md) and the answers submitted in the Outline E3 decision sheet, read back on 17 December 2026.
- [Tenancy workspace E3 boundary](../design/tenancy-workspace.md), [ADR-017](../decisions/ADR-017-charge-lifecycle.md), and the earlier discovery/questions preserved in the [archive](../design/archive/e3-concessions-2026-12-15/README.md).

No newer or conflicting E3 decision was found beyond the recorded 17 December answers.

## 4. Engineering findings — what is true today

### 4.1 Contract history and overwrite paths

- `LeaseForm` and `LeaseUpdateView` allow an active, non-ended lease to edit `monthly_rent`, `end_date`, template and step-up fields. The update path application-logs the change but does not write an append-only before/after `AuditEvent`.
- `LeaseAdmin` exposes the lease as editable in Django admin, outside the service/audit path.
- `RentPeriod` can be added, overridden or regenerated while its window is uncharged; charged periods are locked. Manual periods survive regeneration, but the original future terms can be replaced without a signed-amendment record.
- NNN rates can be staged/overwritten for uncharged future windows; generated rates are tied to a property NNN source. Reset of a generated worksheet is possible only before a charge exists.
- No lease import command was identified in the current management commands; any external import path must be included in the guard before implementation.
- There is no signed amendment/version model. A document-verifiable baseline must be confirmed; original terms already overwritten cannot be invented from history.

### 4.2 Terms by date

`rent_for(date)` reads the latest stored `RentPeriod` or falls back to `monthly_rent`. Fixed leases refuse rent-period rows. `NnnRate` is the dated NNN term and generated rates depend on their property period. There is no single service that reads original terms plus signed changes, handles temporary end/restoration, overlap or supersession, and feeds every forecast, schedule, report, generation and close-out view. The direct edit paths above can make a change today but do not preserve the signed baseline.

### 4.3 Money

- Charges and payments are append-only; balances and charge states are derived. Adjustments are ordinary dated corrections against a specific charge; opening credits are separate. A tenant statement absorbs the correction into its target; the internal reasoning is not tenant-visible.
- Rent/NNN/recovery charges are raised on their due date, never ahead (`P4-Q7`). A future obligation is a forecast, not a stored charge.
- A posted charge can be partially/fully paid, covered by credit or an application, and ended/settled account rules apply. `FundsApplication` rows are the only allocation record. An adjustment or reversal must not rewrite the original or silently reallocate money.
- A signed change to a partially paid, covered, credited or closed period needs its own reviewed consequence; it must not masquerade as a simple future edit. This is the posted-boundary decision.

### 4.4 NNN component relief — material gap

- `PropertyNnnPeriod` stores annual `property_tax`, `insurance` and `cam_maintenance`; generated `PropertyNnnShare` stores only the **total** annual and monthly share. The allocation rounds the monthly building total once and distributes residual cents deterministically to unit shares; the RHP residual reconciles.
- The persisted snapshot therefore does **not** currently hold component-level unit shares. A tax-only relief cannot be guaranteed to the cent from the current generated share alone, and separately rounding tax shares could fail to reconcile with the combined allocation.
- Before promising tax-only NNN relief, the design needs a component allocation/snapshot method and a reconciliation rule, plus evidence for uneven cents and a second source period. That is WP3; the technical investigation and a proposed methodology are approved, but no method or implementation is approved yet.
- ADR-045/047 remain: NNN is property-level annual, the generated worksheet is the source inside its period, missing areas/shares are explicit exceptions, historical snapshots are stable, and expired periods stop rather than guessed continuation. E3 must not change `NnnRate`, redistribute to neighbours, change the vacancy share, reset a charged worksheet or create a second allocator.

### 4.5 Documents, signatures and authority

- `Document` supports the `ADDENDUM` category, a date, tenant visibility, scope links and permission-checked downloads. It has no signature, attestation or e-signature fields. A signed PDF/scan can be stored; there is no signature ceremony.
- The Owner badge is not a permission grant. The 17 December authority decision requires explicit per-account permissions for the current owner and currently authorized manager accounts; implementation must enforce them server-side. The Manager role is not an automatic grant. Billing application remains unapproved.
- Preserve the distinct dates the discovery requires: signing date, staff verification/attestation, effective date and upload/record date. A wrong date must be reviewable; it must not silently rewrite posted history.
- Permission to record an accurate transcription does not confer authority to negotiate or sign an agreement; changes to another user's authority stay with existing security rules.

### 4.6 Progressive use and generation

- RHP has one global financial start; a tenancy from before it needs its starting account before native recurring charges. `needs_starting_account` and activation/generation services enforce the gate. A tenant can be represented, and billed once placed, without a portal login; lack of a login is not a billing gate.
- Rent generation is available through the ledger screen and `manage.py generate_rent_charges`; `activate_leases` is the scheduled-start command. There is **no installed scheduler**; a missed run needs an identified owner. A staff-only tenancy still follows the verification/placement controls.
- A verified lease, a billable account, a portal invitation, public deployment and accounting go-live are separate readiness decisions. The new “verify the current controls before promising partial adoption” requirement must be met before staff rely on the first affected accounts.

## 5. Operational adoption context

**January 1, 2027 is a soft operational adoption goal**, not a hard deadline. Verification of lease records, making a tenancy billable, portal invitation, public deployment and accounting go-live remain separate decisions. No financial start, hard deadline, milestone date or Plane schedule is created by this record or by that goal.

The accounting cutover date remains unset in the existing accounting records. The soft adoption goal does not override that status.

## 6. Approved first increment and work-package status

The following statuses were recorded on 17 December 2026. No package has an implementation start, a date or a per-package Plane ticket.

| Package | Status at 17 December 2026 | Scope / next boundary |
| --- | --- | --- |
| **E3-WP1 — Current terms and evidence** | **Approved — implementation not started** | Verified existing signed lease, preserved evidenced terms, externally signed amendment, supporting evidence, effective dates, revision history and permissions. |
| **E3-WP2 — Rent and review** | **Approved — read-only preview only; implementation not started** | Staff-only prospective rent preview. Applying terms to billing is not approved; billing application authority is undecided. |
| **E3-WP3 — NNN responsibility** | **Technical investigation approved; implementation requires later approval** | May investigate and propose component allocation/snapshot and reconciliation methodology. No NNN rate, share, vacancy, worksheet or allocator change. |
| **E3-WP4 — Posted forgiveness** | **Scope approved; implementation not approved** | Later: targeted existing adjustments, applied funds, credits, closed and settlement limits. |
| **E3-WP5 — Term extension** | **Scope approved; implementation not approved** | Later: original term preservation, added-term rent/coverage, occupancy conflicts, expiry and move-out. |
| **E3-WP6 — General deferral** | **Scope approved; implementation not approved** | Later: actual repayable principal, installments, aging and allocation; separate from starting debt. |
| **E3-WP7 — Premises dependency** | **Scope approved; implementation not approved** | Linked dependency; Properties/E23 review, no assumed retroactive reallocation. |

### Approved first increment — WP1 plus the read-only WP2 preview

The staff-only first increment is approved to:

1. establish a verified record of an existing signed lease;
2. preserve original terms where evidence exists;
3. record an externally signed amendment;
4. attach the supporting document;
5. establish effective dates;
6. preview the resulting rental schedule;
7. identify affected and unsupported obligations;
8. preserve subsequent revisions; and
9. make no changes to live billing.

It is **staff-only**. The preview is **read-only and prospective**. The interface must distinguish recording an agreement from applying it to billing; an agreement can be contractually effective while RHP cannot calculate or apply every component. If any part of a mixed agreement is unsupported — for example a base-rent reduction alongside a property-tax absorption, an insurance responsibility change and a CAM responsibility change — preserve the evidence, preview the supported base-rent component, flag the other components for review and never report the agreement as fully applied or silently omit them.

Tax-only NNN relief is needed before automated billing can be relied on for affected accounts; it does **not** prevent WP1, the rent preview or adoption for unaffected accounts. WP3's technical investigation and proposed component-allocation methodology may proceed; WP3 implementation requires subsequent approval. The first increment does not implement any NNN change.

**No one has permission to apply terms to billing in this increment.** This is not a live amendment-billing release. General deferral, automated refunds, lease-document generation and a new responsibility management system are also outside this increment. The approved first increment is not implemented by this documentation record.

## 7. Transition coexistence and signed-term protection

The first increment changes what RHP can **record and preview**, not how RHP bills today. It must be safe while existing operations continue.

| Existing operation | During WP1 / the read-only preview | Safety boundary |
| --- | --- | --- |
| Active lease edit, admin and direct term writes | Remain available; no global lock | Live fields remain the operations and billing source. The verified record is separate. Divergence is flagged for review, not automatically repaired. |
| Future `RentPeriod` / `NnnRate` edits | Remain available | No E3 write to these paths. The preview reads the verified record; no live schedule or rate changes. |
| Charges, payments, credits, statements, close-out and accounting | Unchanged | E3 has no write path to these records. A preview is never a bill. |
| Documents | Signed supporting evidence may be attached to a verified record | No e-signature or lease-document generation. Original signed evidence is retained. |
| Permissions | Only the explicitly authorized owner/manager accounts may prepare, upload, review, verify and record | Explicit per-account permission; no automatic Manager-role grant. Apply-to-billing permission is absent for everyone. |
| Existing unverified or conflicting terms | Remain as they are and can be flagged | No historical reconstruction, invented baseline or silent correction. |

The safety rules are:

1. **Additive evidence only.** WP1 creates agreement, evidence and component history. It does not edit `Lease.monthly_rent`, `end_date`, `RentPeriod`, `NnnRate`, charges, payments, statements or accounting.
2. **Two truths are visible.** Verified evidence/preview is separate from the live terms. Mark it “Recorded — not applied to billing”; show the last unaffected bill and the first proposed bill. Never imply that the next bill reflects an unapplied agreement.
3. **Drift is detected, not repaired.** Where live terms conflict with verified evidence, show a review flag. Do not auto-correct, backfill or overwrite. Leave unsigned, unsupported or missing-evidence cases unverified/incomplete.
4. **No destructive migration.** No historical reconstruction and no invented terms or charges. Preserve signed evidence and original records.
5. **The first increment preserves, but does not enforce, the signed term.** Signed-term protection in WP1 means the verified evidence and baseline survive later edits. It is not yet a lock on the legacy writers and it does not make the verified record the billing source.
6. **Future guard.** Before any application of E3 terms to billing, the decision maker must settle billing-application authority and how legacy writers are guarded, locked or reconciled against verified terms. That is not a blocker for WP1 or the read-only preview under this additive design. If a hard lock during WP1 is required instead, that is a separate scope decision.

Existing operations therefore continue; no freeze or migration is introduced. The first increment must make the limitation visible and preserve the evidence; it must not claim that live billing has been changed.

## 8. Blocking-decision assessment

**No additional business decision blocks WP1 or the read-only portion of WP2 as scoped.**

- **Billing application authority** is explicitly undecided but is not needed: the first increment has no apply capability and no account has apply permission.
- **Legacy writer guard/lock** is a future decision before applying terms to billing; under the additive, no-live-write coexistence above it is not a blocker for WP1 or the preview.
- **WP3 component allocation methodology** is needed before automated NNN-relief billing for affected accounts, not for WP1 or the base-rent preview. Its technical investigation is approved; its implementation requires later approval.
- **Q1a–d and the parked questions** (evidence exceptions, coverage, paid funds, forgiveness, deferral, extension, tenant wording, accounting) are not required for a staff-only, read-only base-rent preview using attached signed evidence. They remain parked with the work they affect.
- [Lease Responsibilities (E24)](E24-lease-responsibilities.md) is a separate future discovery. It is not a dependency for WP1 or the read-only preview.

This is not a claim that every later step is unblocked. Billing application authority and the transition guard are required before billing application; WP3 methodology is required before automated NNN-relief billing. The first increment is approved but has not started.

## 9. Future component seam — Lease Responsibilities

A separate [Lease Responsibilities discovery](E24-lease-responsibilities.md) is documented as future extension **E24**. It is not part of E3's scope or first increment. It may later describe landlord/tenant responsibilities through lease preparation, amendments, tenancies, maintenance, documents and existing reviewed recoveries; its own discovery questions and boundaries govern that work.

E3's amendment history must accommodate that future without building it now:

- use a **stable signed-agreement record** with its parties, signed evidence, verification, signing and effective dates, and a typed collection of affected changes — one signed agreement may carry a rent change, an additional room, a change in property-tax responsibility and a change in HVAC maintenance responsibility at the same time;
- the first increment implements only the supported base-rent component and records unsupported components as evidenced gaps. It must not make the agreement envelope meaningful only for one rent value or hard-code evidence/history to a single change type;
- future components from a responsibility extension can link to the same signed-agreement identity and history without rewriting the evidence, dates or earlier revisions;
- no responsibility assignment model, schema, UI, defaults, approval conditions, maintenance association or automatic liability/charge/enforcement is built in E3, and no generic contract/rules engine is introduced;
- the separate extension has its own branch and discovery; E3's first increment does not depend on it.

This is a design constraint for WP1, not an additional approved implementation package. It does not authorize a new ADR or responsibility feature.

## 10. Acceptance examples

These are invented examples for testing and discussion; they do not authorize any bill or assert a tenant’s history.

| Test | Scenario and expected outcome |
| --- | --- |
| **A — Preserve posted obligations** | Extension begins August 2022; December 2026 is month 53. A forward-only agreement fixes base at $4,000 through December 2027. December is posted but unpaid. Flag the conflict, leave it unchanged, and require confirmation of the first affected bill. If January is confirmed, its forecast and posted bill agree and the August step does not compound. |
| **B — Partial NNN** | A verified $400 monthly share is $230 tax, $110 insurance and $60 CAM. The owner covers tax only. Expected tenant NNN is $170, once. Also demonstrate an uneven-cent case and a second source period with a different tax amount. If the source is missing, flag incomplete coverage; do not guess a continuation. |
| **C — Expansion** | Base becomes $3,600 with a $600 reduction for January–March. Expect $3,000 for those months and $3,600 in April. No repayment. Confirm possession and the additional expense date independently. Preserve prior area snapshots. |
| **D — Original scheduled change** | The initial agreement has zero base for two months plus NNN. Preserve NNN where applicable. Do not fabricate a charge, debt or later amendment. Distinguish zero from missing rent. |
| **E — Covered charge** | A targeted decrease affects a paid item. Show release and held-credit consequences for review. Do not discard money, reassign it silently or claim a refund occurred. |
| **F — Revision and retry** | A future change is superseded before it starts. Both documents remain traceable. A stale approval cannot override the newer terms. Repeated generation creates no duplicate charge, reduction or accounting event. |
| **G — Extension versus debt** | Six new months of occupancy do not automatically repay earlier rent. Compare waived rent, scheduled repayment and normal rent in the added months; demonstrate separate outcomes before automating any. |
| **H — No changes** | Unamended leases continue to produce the same forecasts, charges, statements, permissions and reports. A staff-only tenancy with no login follows the verified financial gate. |
| **I — Transition coexistence** | A verified record and preview exist. A legacy edit changes a live rent field. The verified record and preview retain the evidenced result; the live change is flagged as divergence, not auto-applied; bills and charges do not change; the apply action is absent. |
| **J — Mixed agreement** | One signed agreement contains a base-rent reduction, an RHP property-tax assumption, an insurance responsibility change and a CAM responsibility change. The first increment previews only the supported base-rent component, preserves all evidence, flags the other three as unsupported and never reports the agreement as fully applied. |

## 11. Test expectations (for the approved implementation, not yet started)

Current behavior to keep under regression:

- `tests/leases/test_lease_templates.py` — fixed/stepped/stated schedule rules, charged-period locks, NNN rates, charge generation and due-date/no-early-charge behavior.
- `tests/leases/test_starting_accounts.py` — starting-account gate and stated schedule.
- `tests/ledger/test_charge_lifecycle.py` — append-only charges, adjustments, close-out, settlement and ended-tenancy behavior.
- `tests/ledger/test_held_credit_repayments.py` — credits, applications, installment schedules, immutability, versions, concurrency.
- `tests/ledger/test_financial_clarity.py`, `tests/ledger/test_bill_presentation.py` — statements, paid vs credited, bill grouping.
- `tests/accounting/test_posting.py`, `tests/accounting/test_ar_aging.py` — journals, AR control, aging installments.
- `tests/properties/test_nnn.py`, `tests/properties/test_e23_audit_regressions.py` — NNN generation/source lifecycle, allocation and snapshots.

Expected additions for the approved first increment and later approved packages:

- **First increment (WP1 + read-only WP2):** date boundaries, fixed/stated/step-up behavior, temporary restoration, overlap/supersession, posted conflicts, first affected bill, stale preview/approval, retry/idempotency, no billing without application, source document and separate dates, original-term preservation, explicit per-account permissions, transition drift flags, no legacy operations blocked and no live billing writes.
- **WP3:** component-level tax share in cents, uneven-cent case, rollover/source period expiry, missing source, one-time tenant effect, no NNN rate/vacancy/worksheet mutation.
- **WP4:** targeted adjustment links, partially paid/covered/credited/closed/settled outcomes, no false refund and preserved audit/accounting.
- **WP5:** original vs effective term, extension rent/coverage, future occupancy conflicts, expiry reporting, actual move-out.
- **WP6:** separate from starting debt; actual principal, installments, aging and allocation; no invented repayment.
- **WP7:** space description/effective date link; no retroactive area reallocation.
- **All:** permissions, tenant-visible wording vs internal reason, no cross-tenant disclosure, and unchanged-unamended-lease regressions.

No tests were run in this documentation pass and no application code changed.

## 12. Risks, dependencies and rollback

- **Overwrite risk:** active lease/Admin edits and future `RentPeriod`/`NnnRate` changes can erase the signed baseline before E3 exists. WP1 must record evidence and flag divergence without blocking current operations; a future guard or lock is needed before applying changes to billing. Existing overwritten terms cannot be invented.
- **Transition risk:** legacy writers remain live in the first increment, so the verified record and live terms can diverge. Recorded-not-applied labelling, drift flags and no auto-repair are required; do not claim live billing is protected until a later approved guard.
- **NNN gap:** component shares are not in the generated snapshot; do not promise tax-only relief until WP3 defines and reconciles a component method. Do not change the NNN source to make it easier.
- **Posted-history risk:** changing partially paid/covered/settled charges must preserve allocations, adjustments, journals and audit. No deletion or silent reallocation.
- **Mixed agreement risk:** supporting only some effects of one agreement must show the unsupported gap and preserve evidence; no misleading fully-applied state.
- **Authority risk:** the first increment permits recording and verification only for the explicitly authorized current owner and manager accounts. Billing application authority is still undecided; the Owner badge is not a commitment authority and finance access remains constrained.
- **Deferral risk:** the historical label does not prove repayment was required. Do not build installments from the 2022 example until the owner’s facts and a current need are established; do not reuse starting-debt machinery without an explicit decision.
- **Operational risk:** no scheduler; partial adoption needs a clear run owner and verified controls. A soft January 2027 target is not permission to rush billing, accounting or deployment.
- **Rollback:** documentation is additive; no data is changed. Any future implementation should be additive and reviewable, preserve originals, keep preview distinct from applied billing, and avoid destructive migration. If an increment is disabled/reverted before it affects bills, no posted history should need rewriting; after it affects billing, corrections must use the existing adjustment/reversal/audit paths. Published docs are never deleted to roll back a change.

## 13. Decisions and next steps

The [decision sheet](../design/e3-concessions-decisions.md) records the four first-batch decisions and preserves Q1a–d and the earlier sections 2–8. The recorded decisions are:

1. **Q0 — scope:** approved for the six capabilities; premises modifications linked through WP7.
2. **First increment:** WP1 plus the staff-only, read-only prospective rent preview from WP2; no live billing.
3. **Posted boundary:** approved as a permanent principle.
4. **Authority:** explicit per-account recording and verification for the currently authorized owner and manager accounts; no mandatory dual approval for ordinary transcription; billing application still undecided.
5. **WP3:** technical investigation and proposed component-allocation methodology approved; implementation requires later approval.

**Remaining:** billing application authority; the legacy-writer guard/lock before billing application; WP3's proposed methodology; and the parked Q1a–d, coverage, forgiveness, deferral, extension, tenant wording/evidence, accounting and related questions. No additional business decision blocks WP1 or the read-only WP2 portion.

E3 is **Next**; the approved first increment is not implemented by this record and has no implementation start date. WP3 technical investigation is approved but not begun here. No new ADR is created: these are product decisions, the architecture remains to be designed, and a decision record follows only if needed.

## 14. Documentation history

- [15 December 2026 discovery archive](../design/archive/e3-concessions-2026-12-15/README.md) — original architecture packet and question sheet; historical evidence, not a second active specification.
- [E3 decision sheet](../design/e3-concessions-decisions.md) — recorded 17 December decisions, preserved old questions and remaining open items.
- [Plain-language brief](../design/e3-concessions-brief.md) — short reader summary.
- [E3 register](../extensions.md) · [roadmap](../roadmap.md) · [ADR-017](../decisions/ADR-017-charge-lifecycle.md) · [Tenancy workspace](../design/tenancy-workspace.md) · [E23 NNN record](E23-business-operations-and-nnn.md) · [Lease Responsibilities discovery](E24-lease-responsibilities.md).
