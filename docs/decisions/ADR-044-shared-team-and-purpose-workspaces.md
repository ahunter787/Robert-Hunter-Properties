# ADR-044 — Shared team and purpose workspaces

**Status:** Accepted · 2026-12-12
**Supersedes:** [ADR-041](ADR-041-owner-and-operations-workspaces.md) and [ADR-043](ADR-043-sticky-workspace.md) in the areas where they distinguish owner and manager views
**Related:** [E23](../extensions/E23-business-operations-and-nnn.md) · [Business Operations and NNN](../design/business-operations-nnn.md) · [E19](../extensions/E19-ownership-records-and-financial-visibility.md)

## Context

The owner/operations split and the sticky role workspace made Robert and Austin use different shells for
what is, in practice, one team. The owner wants identical navigation and work, with a single marker for
Robert's ownership. At the same time the green/blue language remains useful as a distinction between
landlord/property work and business operations.

## Decision

1. **One team.** Robert and Austin share navigation, screens, actions and operational data scope. The
   only visible difference is an **Owner** flag on Robert. There is no owner-only navigation or separate
   landing preference.
2. **Purpose, not role.** Green is the Landlord/property workspace; blue is Business Operations. The
   **only toggle is on Overview**, visible to both. It is not a global switch.
3. **Business records are shared.** Ownership/bank records and Austin's consultant/1099-NEC records are
   part of Business Operations and available to both team members. Tenant and maintenance scopes are
   unchanged.
4. **No role-based shell.** `SUPERADMIN` and `MANAGER` retain their role labels in the backend, but the
   staff presentation and capabilities for Robert/Austin are unified. ADMIN and MAINTENANCE remain
   distinct where their authorization requires it; this decision is about the two-person team.
5. **Superseded state.** The landing preference, workspace switch, owner Finances page and
   owner/operations navigation branch are not part of the target. They are removed as the implementation
   proceeds.

## Consequences

- The role capability matrix and E19 privacy boundary between owner and manager are historical for the
  Robert/Austin pair; they remain useful for tenant/staff and other roles.
- The green/blue toggle moves to Overview only; direct blue records can still render blue and return to
  their green origin.
- Business side must expose ownership, bank and 1099-NEC records without a separate owner-only UI.
- Tests must assert identical team nav/pages and reject any role-specific shell.
