# RHP Design

**Status:** B — Operations desk + persistent sidebar accepted October 18, 2026.
The owner authorized application migration, starting with a Properties review checkpoint.
**Owner approval:** October 17, 2026. **Register:** E11. **Origin:** RHPDEV-98 review.

The Design collection in Outline is the review workspace for diagrams, screenshots, interface
concepts and decisions. Repository sources remain authoritative. Published examples are synthetic.
A private local prototype may use a read-only development-data snapshot; never publish that data.

## Study index

- [Simple cutover first — approved plan, owner answers and implementation](accounting-cutover-plan.md)

- [Financial clarity and editing-workflow audit — findings](financial-audit.md)
- [Financial language, icons and approved amount colors](financial-vocabulary.md)
- [Financial clarity — first implementation release and review checkpoint](financial-implementation.md)
- [Preserved accounting-audit owner notes](financial-clarity-owner-notes.md)
- [Application migration — implemented, final owner acceptance pending](implementation.md)
- [Prior lease activity calculator — separate scoped proposal](prior-activity-calculator.md)
- [Operations Desk interactive prototype and review guide](prototype.md)
- [Design principles and visual language](principles.md)
- [Current-interface audit and case study](case-study.md)
- [Operations desk working plan, navigation and maintenance workflow](navigation.md)
- [Screenshots and observations](screenshots.md)
- [Three interface concepts and comparison](concepts.md)
- [Decisions and owner feedback](decisions.md)
- [Publication and reproducible artifacts](publication.md)
- [Property accounting — a built-in ledger, exported for the accountant](property-accounting.md)
- [B1 readiness — chart, posting contract, AR control and reconciliation](b1-readiness.md)
- [Held credit and starting-debt repayment refinement](held-credit-repayments.md)

## Review sequence

1. Refine the selected direction's [navigation tree and record hierarchy](navigation.md).
2. Review the new menu/task structure against RHP domain guarantees and record feedback in
   [Design decisions](decisions.md); no existing menu is required to survive.
3. Review full-color screen language and interaction examples, then authorize a bounded implementation
   plan separately. Existing concept books remain historical comparisons, not the final visual design.

The Phase 7 corrections are owner-accepted for local merge. This study adds no later-phase product behavior,
accounting, payment processing, request deletion, or altered financial responsibility.

**Property accounting is no longer "later":** the owner approved building it as extension E10 on
October 20, 2026, after comparing the established products. It has its own record
([ADR-026](../decisions/ADR-026-property-accounting.md)) and blueprint rather than being part of this design
study, and it changes nothing in the screens reviewed here.
- [UX review — December 2026](ux-december-2026.md) — experience contract, workflow standard, finance access and Phase 11 inputs
- [Records belong in context](records-in-context.md) — the property/tenancy context rule and PR evidence
- [UX retirement ledger](ux-retirement-ledger.md) — what each UX PR replaces
- [UX PR checklist](ux-pr-checklist.md) — workflow, context and retirement gates
- [Staff workspace simplification](staff-workspace-simplification.md) — role study and one-shell proposal
- [Role capability matrix](../security/role-capability-matrix.md) — manager/admin/owner comparison
- [Business Operations and NNN](business-operations-nnn.md) — one team, green/blue purposes and the NNN model
- [Tenancy workspace](tenancy-workspace.md) — identity-first directory, five local sections, origin-aware return and the E3 boundary (December 2026)
- [Approved shared staff style](approved-shared-staff-style.md) — approved typography, card, width and preservation rules; property-card radius adopted at 12px
- [Phase 1 Individual Tenancy](phase-1-individual-tenancy.md) — approved individual workspace reference (December 2026)
- [Domain navigation](domain-navigation.md) — persistent two-band staff sidebar and cross-domain handoffs (ADR-046)

- [E3 — Lease Amendments and Concessions record](../extensions/E3-lease-amendments-and-concessions.md) — approved scope, first increment, transition design, findings and work packages (17 December 2026)
- [E3 decision sheet](e3-concessions-decisions.md) — recorded decisions, remaining questions and preserved earlier questions
- [E3 manager brief](e3-concessions-brief.md) — short plain-language summary and approved first step
- [E24 — Lease Responsibilities](../extensions/E24-lease-responsibilities.md) — separate Discovery/future-development extension; no implementation
- [E3 15 December discovery archive](archive/e3-concessions-2026-12-15/README.md) — historical discovery and original questions
