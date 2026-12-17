# Tenancy workspace

**Status:** first development slice implemented; approved Phase 1 styling applied (December 2026)
**Inputs:** `RHP-Phase-1-Approved.zip` (Individual Tenancy package), the earlier Tenancies/rent context pack and the approved shared staff tokens
**Approved references:** [Phase 1 Individual Tenancy](phase-1-individual-tenancy.md) · [Approved shared staff style](approved-shared-staff-style.md) · [rhp-shared.css](rhp-shared.css)
**Related:** [Phase 3](../phases/phase-03-lease-management.md) · [Phase 4](../phases/phase-04-rent-ledger.md) · [ADR-020](../decisions/ADR-020-tenancy-lifecycle.md) · [ADR-029](../decisions/ADR-029-lease-future-and-people.md) · [layout primitives](layout-primitives.md)

## Purpose

One tenancy record should answer who is here, under what agreement, what happens next, and what money needs attention. The identity header and five local sections replace the previous seven flat tabs without changing the lease, ledger or permission rules.

## Routes and sections

Canonical tenancy workspace: `/manage/leases/<pk>/?section=`

| Section | Content |
| --- | --- |
| **Overview** | Identity, two-column persistent term, Current agreement, Rent & Payments and Recent activity |
| **Lease** | Rent schedule and Terms side by side; Tenants below, with no secondary tab strip |
| **Rent & Payments** | Existing ledger, bill view, corrections and money actions |
| **Documents** | Lease documents and Insurance in one card, with no secondary tab strip |
| **History** | Payment records first, then other lease activity |
| Move-out | Ended tenancies only; existing settlement and reopen safeguards remain |

The ledger route `/manage/ledger/leases/<pk>/` defaults to Rent & Payments. An explicit `section` still opens its requested section. The directory remains Phase 2's surface; this pass does not redesign it.

## Preserved deep links

| Old | Current |
| --- | --- |
| `section=ledger` | Rent & Payments |
| `section=terms` | Lease, focused on the Terms block |
| `section=rent` | Lease, focused on the Rent schedule block |
| `section=tenants` | Lease, focused on the Tenants block |
| `section=insurance` | Documents, focused on the Insurance block |
| `section=history` | History |

Search, status, expiring, archived and page filters survive local navigation. The query string is bounded; an arbitrary return URL is not accepted.

## Directory

`/manage/leases/` is one identity-first row per lease:

- tenant names and primary contact;
- property, unit and property type;
- occupancy status and financial-account state;
- term progress with a linear meter;
- one next provable event;
- monthly base rent labelled as current, starting or last.

It starts with the existing query and does not build a ledger per row. `tests/leases/test_tenancy_directory.py` checks query growth at 1, 10 and 25 rows.

## Identity, term and Overview

The individual workspace uses the approved shared system UI stack and the values in
[approved-shared-staff-style.md](approved-shared-staff-style.md). The identity keeps the lifecycle pill,
property/unit/type metadata, existing occupancy/financial-account metadata, co-tenant roles, a
right-side contact control and the existing edit/lifecycle actions. The "Tenancy · Property" eyebrow is
removed; the contact control uses the existing dialog and permissions.

The shared term card sits below the local navigation on every tab. It stays two-column: start/end,
elapsed bar and time remaining on the left; the next verified rent change with date, signed delta and
resulting amount on the right. No forecast is invented.

Overview follows the approved Phase 1 set:

- **Current agreement** — effective monthly base rent and due day, current rent-period note, NNN and
  selected-bill unit-recovery/utility facts, the selected bill total, scheduled amounts when no bill
  exists, and scoped Lease/Recoveries links.
- **Rent & Payments** — Due now and its date, past due, one identified bill's paid/remaining bar,
  credit applied distinct from payments, prior-debt explanation when the account and bill differ, and
  the local money link. Account balance, available credit, deposit held, payments received and the
  latest-bill summary moved out of Overview and remain in Rent & Payments/History.
- **Recent activity** — dated bill and payment events from all-history ledger data, with a link to
  History. Payment history remains first on the History tab.
- **E3 adjustments** — omitted until a verified chain exists; no selector, count or synthetic examples.

## Origin and return

The directory sends `from=tenancies`; the Rent & Payments queue sends `from=queue`; a Unit link sends `from=unit`. Tenancies stays selected through a lease entered from the directory. The queue keeps Rent & Payments selected and returns to its filters. Recoveries validates a return to a tenancy and preserves property context; it never accepts an open return URL.

The origin and only its whitelisted filters are remembered in the staff session while the visit is open, so a ledger action redirect returns to the same directory/queue context. An explicit `from` wins. Opening the directory or the queue is a fresh root and clears the remembered origin.

## E3 boundary

The study's linked amendments, temporary reduction and adjustment history are illustrative. There is no supporting amendment/concession record, so the slice:

- does not infer a chain from overrides, corrections or payment shortfalls;
- does not render a Rent adjustment history without supported records;
- keeps existing corrections and account actions available;
- leaves E3 (concessions) at Next for its approved first increment; the [E3 Lease Amendments and Concessions record](../extensions/E3-lease-amendments-and-concessions.md) records the 17 December 2026 decisions, but nothing is implemented yet.

A draft with an NNN activation blocker shows the reason and the places to resolve it before activation:
the property NNN worksheet, the explicit NNN amount form, and missing square footage where applicable.

The term meter is a linear progress measure, not a Bar Form. It uses an accessible `role="progressbar"`; Bar Form remains the countable distribution primitive for property unit status and recovery allocation.

## Verification

- `tests/leases/test_workspace.py` — five sections, aliases, shared record shell, activation order, no secondary tab strip, focus targets, origins, origin through ledger redirects, permissions.
- `tests/leases/test_tenancy_directory.py` — identity, status semantics, term/next event, query growth.
- `tests/leases/test_tenancy_overview.py` — approved Overview cards, selected bill/NNN/utilities, term delta, Recent activity, account metadata, future/no-bill, payment-first history and Recoveries return.
- Full suite and lint must pass.
- Browser review at 1440, 1024, 820, 390 and 320; the mobile directory stacks and the workspace header/actions wrap without horizontal page overflow. Local tabs wrap as one group.
- Computed browser check: system UI display, 46px title at 1440, 17px tabs, 21px sentence headings, 17px content body and a 12px `.property-card` radius (adopted 14 December 2026).
- Approved-style captures (temporary preview fixture, removed after capture): [Overview 1440](artifacts/ux-phase1-approved-2026-12/tenancy-overview-1440.png), [Overview 1024](artifacts/ux-phase1-approved-2026-12/tenancy-overview-1024.png), [Overview 390](artifacts/ux-phase1-approved-2026-12/tenancy-overview-390.png), [Overview 320](artifacts/ux-phase1-approved-2026-12/tenancy-overview-320.png), [Lease 1440](artifacts/ux-phase1-approved-2026-12/tenancy-lease-1440.png), [Rent & Payments 1440](artifacts/ux-phase1-approved-2026-12/tenancy-money-1440.png), [Documents 1440](artifacts/ux-phase1-approved-2026-12/tenancy-documents-1440.png), [History 1440](artifacts/ux-phase1-approved-2026-12/tenancy-history-1440.png), [History 390](artifacts/ux-phase1-approved-2026-12/tenancy-history-390.png), [filtered directory](artifacts/ux-phase1-approved-2026-12/tenancies-filtered-1440.png), [directory](artifacts/ux-phase1-approved-2026-12/tenancies-directory-1440.png), [property detail](artifacts/ux-phase1-approved-2026-12/property-detail-1440.png), [property list](artifacts/ux-phase1-approved-2026-12/properties-list-1440.png), [contact popout 1440](artifacts/ux-phase1-approved-2026-12/contact-popout-1440.png), [contact popout 390](artifacts/ux-phase1-approved-2026-12/contact-popout-390.png).

## Known limitations

No renewal/extension action, month-to-month state, formal amendment record, concession chain, reminders, late fees or AutoPay is added. A term-past ACTIVE tenancy remains active until a person ends it; the workspace marks it for review. Payment history is derived from existing transactions; there is no separate history table.
