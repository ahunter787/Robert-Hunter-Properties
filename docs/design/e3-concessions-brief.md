# E3 — Lease amendments and concessions: approved first step, remaining questions

**For:** the owner and manager
**Status:** Decisions recorded 17 December 2026. E3 is **Next** — the first increment is approved; implementation has not started. Billing application authority and the remaining questions are still open.
**More detail:** [E3 record](../extensions/E3-lease-amendments-and-concessions.md) · [Decision sheet](e3-concessions-decisions.md) · [Plane — RHPDEV-106](http://10.60.0.227:8080/rhp/browse/RHPDEV-106/)

## Why this matters

The current agreement is sometimes spread across a lease, an addendum, a side letter and old statements. Reconstructing it takes time and a tenant can wait too long for a clear answer. One signed agreement can change several things at once: the rent, who pays a property expense, the space being rented, or the end date. RHP should be able to show what the agreement says and what is due without losing what was signed before.

## What we can do today

RHP already holds the physical portfolio, tenancies, rent schedules, charges, payments, statements, documents and property-level NNN. It can upload a signed addendum as a document. It cannot yet record a signed amendment or concession as a first-class agreement, preview a future rent change against the original schedule, or show a signed term change as its own history. Those are the gaps this work addresses.

A signed PDF is not the same as an e-signature. The approved first increment stores the signed document and the staff checks around it; it does not add an e-signature service. A tenant can be represented in RHP before having a portal login.

## What is approved

- E3's scope now covers all six contractual and financial capabilities: permanent rent modifications, temporary reductions, RHP assumption of NNN expenses, forgiveness of previously posted amounts, term extensions and deferral/repayment arrangements. Premises modifications are a linked dependency, not one of the six.
- The first increment is **WP1 plus the staff-only, read-only prospective rent preview from WP2**. It establishes a verified record of an existing signed lease where evidence exists, records an externally signed amendment with its supporting document and effective dates, previews the resulting rent schedule, identifies affected and unsupported obligations, and preserves revisions.
- It makes **no changes to live billing**. Nobody has permission to apply terms to billing in this increment.
- The posted boundary is approved as a permanent principle: existing charged obligations stay, including unpaid charges; exceptions require an explicit reviewed adjustment; a signed effective date is never silently shifted.
- The currently authorized owner and manager accounts have explicit permission to prepare, upload, review within their existing permissions, verify an accurately transcribed agreement and record it. This is not an automatic grant to every future Manager. Mandatory dual approval is not required for ordinary transcription. Recording does not give authority to negotiate or sign.
- **WP3** may proceed with technical investigation and a proposed component-allocation methodology. Its implementation requires later approval. Tax-only NNN relief is needed before automated billing can be relied on for affected accounts; it does not stop WP1, the preview or adoption for unaffected accounts.

The first increment is approved but not started. **Billing application authority remains undecided.**

## What the first increment does and does not do

It **records and previews**. It does not change live lease terms, rent schedules, NNN rates, charges, payments, statements or accounting. Existing operations keep running without a global lock. The verified record is separate from the live terms; the interface must mark it **“Recorded — not applied to billing”**, show the last unaffected bill and the first proposed bill, and flag any drift between live terms and verified evidence for review. It must not auto-correct or backfill.

If an agreement changes more than RHP can yet support — for example, a base-rent reduction plus a property-tax assumption, an insurance responsibility change and a CAM responsibility change — the first increment previews the supported base-rent component, preserves all the evidence and flags the other effects as unsupported. It never calls the agreement “fully applied” or silently drops a part.

Outside this increment: live amendment billing, general deferral, automated refunds, lease-document generation and a new responsibility management system. NNN rates, shares, vacancy and worksheets are unchanged.

## Transition safety

The first increment preserves the signed evidence and original terms; it is not yet an enforcement lock on the existing lease writers. During the transition, existing edit paths remain available and can diverge from the verified record; the product must show a review flag, make the limitation obvious and never silently change bills. Before any terms are applied to billing, the decision maker must settle billing-application authority and how legacy writers are guarded, locked or reconciled. A hard lock during WP1 would be a separate scope decision.

## What the decisions settle

The [decision sheet](e3-concessions-decisions.md) records the answers, their role-based decision maker, date and source. The four first-batch decisions are recorded:

1. **Scope:** approved for the six capabilities; premises modifications linked through WP7.
2. **First increment:** WP1 plus the staff-only read-only prospective rent preview from WP2.
3. **Posted boundary:** preserve every charged obligation; exceptions are explicit reviewed adjustments.
4. **Authority:** explicit per-account permission for the current owner and manager accounts; mandatory dual approval is not required for ordinary transcription; billing application authority remains undecided.

**No additional business decision blocks WP1 or the read-only portion of WP2 as scoped.** The remaining questions — billing application authority, a legacy-writer guard before billing application, the WP3 methodology and the parked Q1a–d and work-specific questions — are preserved in the decision sheet.

## Separate future work — Lease Responsibilities

[Lease Responsibilities](../extensions/E24-lease-responsibilities.md) is a separate discovery, not part of E3 or this increment. E3's amendment history must nevertheless allow one signed agreement to carry several kinds of change (for example rent, an additional room, property-tax responsibility and HVAC maintenance responsibility) so a future responsibility extension can link to the same evidence and dates without rewriting them. That is a design constraint only: no responsibility model, screen, default, approval condition, maintenance association or automatic liability/charge/enforcement is built now.

## Adoption target

**January 1, 2027 is a soft operational adoption goal, not a deadline.** Verifying lease records, making a tenancy billable, inviting a tenant to a portal, public deployment and accounting go-live are separate decisions. None of them follows automatically from this approval or from the target date.

**Plane:** `RHPDEV-106` is the E3 mirror. The answered fold question `RHPDEV-118` is preserved; it is not reopened.
