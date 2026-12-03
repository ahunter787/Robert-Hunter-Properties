# ADR-036: Post-tenancy charges with their just cause (E6)

- **Status:** Accepted — owner-approved as the next E10 build (E10-Q6)
- **Date:** 2026-12-02
- **Extension:** E6, branch `rhp-e6-post-tenancy`
- **Depends on:** Phase 6 documents (ADR-022), move-out settlement (ADR-031), B1 readiness §9 (ADR-032)
- **Relaxes:** one line of the charge rule in `refuse_if_not_chargeable`; nothing else

## Decision

A tenancy that has ended may still take a **remedial** charge — damage, cleaning, unpaid rent, a
returned payment (NSF), an early-termination fee, or another evidenced cost — and every such charge
carries its just cause:

- a **reason code** (`DAMAGE`, `CLEANING`, `UNPAID_RENT`, `NSF`, `EARLY_TERMINATION`, `OTHER`);
- the **lease clause** it rests on;
- **staff-only evidence** filed against the tenancy, at least one document — except `UNPAID_RENT`,
  where the ledger is its own evidence.

The charge is `ChargeKind.POST_TENANCY`, never in `SCHEDULED_KINDS`, so ending a tenancy never cancels
it and no rent is ever generated after the end date.

**The relaxation is one function.** `refuse_if_not_chargeable(lease, post_tenancy=True)` permits an
ended tenancy and refuses anything else the rule already refused. A settled account still takes
nothing: it is reopened first, exactly as before. The rule stays in the service so the view, the
charge generator and any future schedule inherit it.

**Evidence is append-only.** `ChargeEvidence` links a charge to a `documents.Document`. It is added and
never edited or removed; a charge whose evidence was wrong is reversed, which carries its own reason.
Evidence must belong to the same tenancy and be staff-only — the same rule deposits already use.

**Posting follows the reason, not the description.** Damage and cleaning are recovery income (4350),
unpaid rent stays rent (4000), and the rest are other income (4900). A retained deposit still posts
nothing by itself: the documented charge-then-apply method (ADR-032 §9) raises the charge first and
applies the deposit against it (Dr 2300 / Cr 1200), so the retention is recognised through the charge
and no clearing account is invented.

## Alternatives rejected

- **Reopen the ended tenancy to bill it.** That was the workaround until E6 existed. It rewrote
  occupancy to record a debt and left the ledger claiming the tenancy was running — the record lied
  about the thing it exists to make legible.
- **A free-text reason.** A closed set keeps reports and the accountant mapping honest, and it is what
  the owner asked for in P4-Q3 ("a reason code").
- **Evidence by note only.** A dispute is answered with the document that was filed at the time.

## Boundaries

No recurring charge after an end; no post-tenancy charge on a draft, future or running tenancy; no
editing a posted charge; no tenant-facing change — evidence is staff-only and the tenant statement
already shows the charge it belongs to. Tenant-visible evidence is refused deliberately: the
"evidence" of a deduction is the office's file, not a tenant-published document.

## Consequences

- The move-out flow can now retain a deposit against a real charge, so `deposit_control_tie()` reaches
  zero after the application instead of carrying a documented pending difference.
- The charge screen, the ledger panel and the posting path share one definition: `charge_refusal`
  decides whether the ledger offers a normal charge, and the post-tenancy screen offers its own act.
- Tests: `tests/ledger/test_post_tenancy_charges.py` and `tests/accounting/test_post_tenancy_posting.py`
  cover the allowed and denied matrix, the reason-to-account mapping and the deposit application.
