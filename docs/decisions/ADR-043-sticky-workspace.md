# ADR-043 — The staff workspace is sticky

**Status:** Superseded by [ADR-044](ADR-044-shared-team-and-purpose-workspaces.md) · 2026-12-12
**Related:** [ADR-041](ADR-041-owner-and-operations-workspaces.md) · [Records in context](../design/records-in-context.md) · [E22](../extensions/E22-owner-and-operations-workspaces.md)

## Context

The first owner/operations implementation derived the sidebar from the current URL. Opening
`/manage/properties/` from the Business overview therefore fell back to the Operations labels and
renamed **Portfolio** to **Properties**. A navigation click must not change which workspace the owner is
working in.

## Decision

- The active staff workspace is stored in the session as `rhp.staff_workspace` (`business` or
  `operations`).
- A SUPERADMIN starts in the workspace stored in `User.landing_workspace` when no session value exists.
- The top switch is a POST-only route; it stores the session choice and redirects to the workspace home.
  It does not change the saved landing preference.
- Navigation and the switch read the session workspace on every staff page, so Portfolio/Properties,
  Today, and the owner-only Finances/Reports surfaces stay in the selected shell.
- Finances renders in the Business shell because it is an owner-business surface.
- Managers, admins and maintenance users always use Operations; the switch is SUPERADMIN-only.

## Consequences

- A property, unit, tenancy or report opened from the Business sidebar keeps the Business navigation.
- Direct links still open their record; the shell is the owner's current workspace, not a URL mode.
- The `?workspace=` query remains only as a compatibility redirect to the session switch.
- Tests cover sticky navigation across property, unit, tenancy and reports pages, and the switch's
  permission and preference behaviour.
