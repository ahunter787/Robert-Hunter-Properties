---
name: rhp-live-ui
description: Apply and preserve RHP's live navigation, record shell, cards, typography and layout primitives when changing management or tenant pages — breadcrumbs, record tabs, disclosures, page-wide column tracks, action bars and button hierarchy. Use for implementation and visual review of the running Django portal, not for Outline/Plane diagrams or printable exports.
---

# RHP live UI patterns

This skill keeps the live website coherent. It is a checklist, not an automatic fix: the CSS primitives
and the tests are what enforce the result.

## Scope

Use this skill for RHP screens served by `templates/`, `assets/css/input.css` and the live Django app. Do
not apply it to diagrams, documentation wireframes or printable form exports; use
`rhp-design-diagrams` for those.

Read `docs/design/principles.md` and `docs/design/layout-primitives.md` before changing a screen. Prefer
an existing primitive over a page-specific flex/grid rule.

## Rules

### Local expansion

- Expand/collapse that changes only the current page is a native `<details>`/`<summary>` disclosure.
- Do not use an anchor with a fragment, a server round-trip or a full page reload for transient state.
- Render the content once; set the server's initial `open` state; let the browser toggle it.
- The control must keep the reader's scroll position.

### Focus popouts

- A popout/focus card uses a native `<dialog>` opened with `showModal()`, so the page dims through
  `::backdrop` and focus is trapped. Close it on the close control, Escape, and any click in the dim
  area; return focus to the trigger and reset its `aria-expanded`.
- Position an anchored popover beside its trigger (for example the tenancy contact card under the
  contact button), clamped to the viewport and re-evaluated on resize/scroll. Never leave a dialog at
  the UA top-left because the reset removes its auto margin.
- The unit popout is the existing right-side sheet variant; it uses the same close/outside/Escape/focus
  contract. Do not invent a third dismissal model for a new record popout.
- Keep the static card fallback/server-rendered content; the modal adds focus behavior, it does not
  replace the record link or the no-JavaScript contact details.

### Comparable columns

- Three comparable values use `.workspace-row-grid`, not `display:flex; justify-content:space-between`.
- The owning workspace sets `--workspace-row-columns` once; separate cards on the same page share it.
- Do not use `max-content` for a middle or trailing track when two cards must align; use a fixed track or
  a shared token.
- Collapse to one column at the agreed mobile/tablet breakpoint and verify no horizontal page overflow.
- Actual tables use `.rhp-table`; a parent-owned grid may use `subgrid`.

### Peer actions

- Put peer actions in `.rhp-action-bar`.
- Use one variant (normally `.rhp-btn-secondary` for peers) and keep a single `.rhp-btn-primary` only
  where there is a clear next action.
- Never mix a `.rhp-btn` with a plain `.rhp-link` in the same action row.
- Keep the bar transparent. Reset form margins; keep button heights equal.
- Secondary hover stays neutral in the action bar, with a visible focus ring.

### Domain bands

- One persistent staff sidebar: Overview above a green **Landlord** band and a blue **Business
  Operations** band.
- Full access has ten primary destinations: Overview; Properties, Tenancies, Rent & Payments,
  Maintenance, Inbox; Banking, Recoveries, Accounting, Reports.
- Both bands stay visible on every staff route where permission allows. The destination chooses the
  page theme, header label and active item; there is no global purpose switch.
- Overview is the only selector. Search is a header control; Settings is a neutral footer popover.
- Recoveries owns NNN and utilities. Accounting's local tabs are Income & Expenses, Journals, Chart of
  Accounts and Close; Banking and Reports are primary destinations.
- Cross-domain modules use the owning workflow's colour and hand off with stable record IDs/filters.
- Navigation only exposes destinations the server will actually allow; deep links still enforce 403.

### Record navigation

- Primary navigation is still the persistent two-band staff sidebar. The page destination owns
  the active item; do not add a second sidebar or a purpose switch.
- Every record page uses one breadcrumb at the top of the record, with `.property-detail-nav`
  spacing: 15px, links `#22624e`, margin `0 0 14px`. Put it above the record identity, not below it.
- Every record page uses one local tab strip, `.rhp-record-tabs` (unit and tenancy), at 17px
  (16px below 760px), gap 24px/18px, one wrapping group, green active underline. Do not add a second
  tab strip inside Lease or Documents.
- A task-blocking notice (for example an NNN activation blocker) sits below the local tabs and
  before the record content. It does not sit above the local navigation.
- Old section deep links remain presentation links: `terms`, `rent`, `tenants` and `insurance`
  display the single section and scroll/focus the requested block. They never restore the old
  secondary menu.
- Record navigation is green in the Landlord workspace. Blue Business Operations sections keep
  their own section-tab treatment; cross-domain handoffs use the owning workflow's color.

### Approved shared staff style: cards and type

The approved Phase 1 Individual Tenancy package supersedes the earlier Shared tenancy specimen and the
comparison pack. Use the tokens in `docs/design/rhp-shared.css` and the rules in
`docs/design/approved-shared-staff-style.md` and `docs/design/phase-1-individual-tenancy.md`.

- System UI stack everywhere. No DM Sans; Georgia only on the R brand mark. No new font download.
- Record name `.rhp-record-title`: 700, clamp 30–46px, 30px at 820px and below, line-height 1.13,
  tracking -.03em. Portfolio card names use 23–34px.
- Cards `.rhp-card`: white, 12px corners, 24px desktop / 20px small padding, approved border/shadow.
  `.property-card` uses 12px corners (adopted 14 December 2026); do not reintroduce the 14px baseline.
- Card titles `.rhp-record-heading`: 21px bold sentence case. Reading text 17px; rows/actions 16px;
  metadata/breadcrumbs 15px; labels 12px uppercase.
- Tabs 17px; buttons 16px with 12px control radius; badges 15/13px and the approved pill/status pairs.
  Headline money 36/31/29px system bold tabular; row money 16px.
- Approved focus ring, green canvas, white cards, `#163d31` headings, `#26352e` body and `#52665d`
  secondary. Keep occupancy, vacancy and out-of-service distinct from financial/term roles.
- Properties/Units apply the shared style and **must keep** the residential/commercial icons and
  labels, blue expense-recovery panel, NNN values, recovery table/actions, Edit property, Add unit,
  every expanded-card action, photos, disclosures, counts, empty states and all data. These are not
  omissions to copy from a style specimen.
- Tenancy uses the new approved identity (status pill, contact, metadata, co-tenant roles, existing
  actions), five tabs, persistent two-column term card with next-change delta/result, selected-bill
  Current agreement, Rent & Payments with credit/prior-debt notes, restored Recent activity and
  payment-first History. Keep the existing occupancy/account line and operational controls omitted
  from the specimen. No E3 selector or synthetic adjustment UI.

### Existing routes

- Do not convert a page-navigation menu into in-page tabs as a drive-by change. Route destinations are
  defined by the domain-navigation handoff and ADR-046.

## Workflow

1. Inspect the current markup and the existing primitives; do not add a new class for a one-off.
2. Change the smallest owning CSS/template scope.
3. Add or update a rendered-HTML test for the primitive usage.
4. Run the full gates.
5. Inspect the real page at 1440px and 390px; for column/action changes, measure positions rather than
   trusting the template classes alone. Capture before/after screenshots under
   `docs/design/artifacts/ux-e18-review/`.
6. If a new pattern is genuinely needed, add it to the primitives and document it; never leave the next
   page to rediscover the same fix. Navigation, type or card changes update this skill and the approved
   shared-style reference together.
