# ADR-042 — Records belong in context

**Status:** Accepted · 2026-12-12
**Related:** [Records in context](../design/records-in-context.md) · [UX retirement ledger](../design/ux-retirement-ledger.md) · [E22](../extensions/E22-owner-and-operations-workspaces.md) · [ADR-041](ADR-041-owner-and-operations-workspaces.md)

## Context

The December UX study treated the property as the information hub. The first landing-page slice wired
navigation to legacy lists; a Portfolio item that opens an old property table is a link, not a workflow.
Staff should not leave a tenancy, open a global module, select the tenant again, and find the document.

## Decision

1. The property is the primary contextual record. Its workspace exposes units, tenancies, money,
   recoveries, maintenance, documents and ownership in one addressable page.
2. The tenancy record exposes its lease, people, payments/statements, documents, insurance, maintenance,
   history and move-out without leaving the record.
3. The unit record exposes its current/upcoming tenancy, maintenance, documents and photos.
4. Global lists remain for cross-property work. They link to the same canonical contextual record and
   action, not to a second copy or a reselection flow.
5. Every UX PR records the old surface it retires in `docs/design/ux-retirement-ledger.md`, and a test
   verifies deleted templates/redirected routes. A primary nav item may not point at an unmigrated legacy
   page.
6. `AGENTS.md` carries the rule so future agents do not rebuild the overlay.

## Consequences

- Portfolio, property, unit and tenancy templates and their navigation are rebuilt together; the old
  property shell, navigator and pagination partial are retired.
- Tests must prove contextual access and global-list equivalence; a new page without a record context is
  not complete.
- Global modules are not removed merely for being global; they are retained as cross-property views.


## Implementation note — 2026-12-12

The owner asked for the old **Properties/Units** screens to be restored. That portion of the property/unit
workspace proposal is rolled back: the old `properties_workspace`, property navigator, property/unit lists
and detail pages are back. The tenancy context (documents, insurance, history) and the rule itself remain.
The rollback is recorded in the [retirement ledger](../design/ux-retirement-ledger.md).
