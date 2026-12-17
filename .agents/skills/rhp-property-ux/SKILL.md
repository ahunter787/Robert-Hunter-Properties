---
name: rhp-property-ux
description: Apply RHP's property and unit UX conventions when changing the Properties portfolio, property pages, unit popouts, unit workspaces, or NNN/recovery actions. Use for implementation and visual review of the running Django portal, alongside the rhp-live-ui primitives.
---

# RHP property and unit UX

Use this with the `rhp-live-ui` skill and `docs/design/layout-primitives.md`. This is the property/unit
surface contract; do not invent a second card, navigation or action pattern for one page.

## Visual reference

Follow the supplied Properties/Recoveries reference deck:

- page canvas: ultra-light warm yellow `#f4f4ef`
- property cards: clear white `#ffffff`, not green-tinted cards
- forest text and primary actions: `#163d31` family
- recovery panel: pale blue business surface
- NNN/RHP emphasis: restrained gold/amber, never the only signal
- record shell, navigation, card geometry, page width, surface/shadow and display type follow `rhp-live-ui` and [approved shared staff style](../../../docs/design/approved-shared-staff-style.md); this skill adds only property-specific composition below
- no decorative gradients or page-specific color experiments

## Approved shared style: preserve the property content

Properties/Units adopt the approved shared typography, card surface/colour/shadow, approved page width
and shared styling. The property-specific content is part of the implementation, not an omission to
copy from a style specimen:

- keep residential/commercial icons and their accessible labels;
- keep the blue expense-recovery panel, NNN values, recovery table and recovery actions;
- keep **Open property**, **Edit property**, **Add unit** and every expanded-card action;
- keep photos, disclosure controls, counts, empty states and all data;
- `.property-card` uses **12px** corners. The 14px baseline is superseded; do not reintroduce it.
  Card surface colour/shadow follow the approved shared style.

## Portfolio cards

- One white card per property with photo/fallback, a residential/commercial icon to the left of the
  property name, total area, and commercial feature summary when applicable. Do not overlay the icon
  on the photo. Do not print "Commercial property" / "Residential property" as an eyebrow; the icon is
  the signal and carries an accessible label.
- For the unit status bar, use the **Bar Form** skill (`bar-form`) and its reusable primitive.
- Replace the old one-line occupancy/stats sentence with a contained status bar:
  one segment per unit, so two vacant units are two separate gold segments. Occupied is green,
  vacant gold, out of service red. Do not make the bar full-width.
- The counts live in a three-line hover/focus tooltip, not a permanent legend: Occupied, Vacant,
  Out of service, all the same text size, with larger colored dots. Hide the hint until hover/focus.
- Do not add an open-work/wrench indicator.
- Property names use the standard RHP/PDF sans stack, not Georgia or another display serif.
- Expand/collapse is a native `<details>`/`<summary>` disclosure.
- The toggle is a fixed-size circle with a CSS triangle, not a text `+`/`−`:
  right when collapsed, down when expanded. Center it geometrically.
- Units are the first element in the expanded card. Then the blue recovery/NNN panel.
- Building amenities belong to the lower property details section, not the expanded card.
- The unit counter sits inline with the **Unit** table header, e.g. `Unit (2 Total)`.
- **Open property →** sits at the right of the Units heading, not in the action bar.
- Edit property / Add unit are a right-aligned footer below the recovery/NNN panel.
- Unit name in the table opens the popout; there is no separate "Open unit" action column.
- Keep navigation (open/back) visually separate from action buttons.

## Page gutter

- The green property workspace owns one gutter token: `--workspace-gutter: 32px`.
- `.green-workspace .portal-main` has no extra outer padding; the portfolio/unit content is the
  surface that supplies the gutter.
- Do not center `.green-portfolio` or `.unit-workspace` with `margin: 0 auto`; they are left-aligned
  so the distance from the sidebar is identical on the Properties list, property page and unit page.
- Keep the first content x-position stable between the portfolio and unit workspace. RHP uses the
  Landlord Today gutter: 32 px desktop and 17 px phone.
- A page-specific `max-width` must not introduce its own left margin. Prefer full-width content with
  a sane max width and `margin-left: 0`.

## Navigation destinations

Use the shared record shell in `rhp-live-ui` for the breadcrumb, open identity, record tabs and
record cards. Keep only these property-specific destinations and permissions here.

- Portfolio page: action bar contains New property.
- Property page: static card, no collapse control; actions only Edit property and Add unit.
- Unit page: the shared breadcrumb is `← All properties / Property / Unit`; its workspace tabs are
  Overview, Lease & tenant, Recoveries, Files, Maintenance.
- Direct property/unit URLs remain canonical; keep old bookmarks working.
- The property recovery card is a blue Business Operations module inside the green page. Its
  **Open recoveries** link goes to blue Recoveries filtered to this property; the NNN row carries
  `category=nnn`. Recoveries **View property** returns to the same green property.
- Property Documents, Insurance and Activity are contextual links on the property record; they do not
  belong in the primary sidebar.

## Unit popout

- Clicking the unit name opens the HTMX popout; its only navigation/action is **Open unit workspace**.
- No X, Close, or Back-to-building buttons.
- Close by clicking the darkened backdrop or pressing Escape.
- Return keyboard focus to the originating unit name.
- Do not add a second "Open unit" link in the row.

## Actions

- Peer actions use `.rhp-action-bar` and consistent `.rhp-btn-secondary` styling.
- Inline recovery navigation actions (`Open recoveries`, `Open NNN`, `Set up NNN`) use blue recovery
  treatment. Local navigation such as **Open property** uses the green local-link treatment. Keep
  the two meanings distinct; these are navigation, not white action buttons.
- Reserve `.rhp-btn` / `.rhp-btn-secondary` for actual peer actions (Edit property, Add unit, Open unit
  workspace), not for inline record navigation.
- One primary action per context; keep navigation links distinct.
- Preserve the existing blue recovery panel and NNN special treatment.

## Verification

- Rendered-HTML tests for: white-card markup, triangle toggle, static property page, top breadcrumbs,
  unit-name popout trigger, no duplicate unit action column, popout contents, and standard recovery
  buttons.
- Browser-check 1440 and 500/390 widths; no horizontal overflow; triangle centered.
- Run `make test`, lint and Django checks.
- If a new primitive is genuinely needed, document it in `docs/design/layout-primitives.md` rather than
  leaving the next page to rediscover it.


## NNN and recovery correctness

- A generated worksheet is the source of the unit's NNN rate. Resolve it when a
  lease is activated or scheduled after generation; do not bill rent without a rate
  or an explicit activation exception.
- At period end without a replacement, stop NNN and show the missing-period state.
  Carry-forward creates a reviewed next draft; it never auto-posts.
- Snapshot total area, unassigned area and RHP monthly at generation. Generated
  history must not change when the property's current area changes.
- Cards, Recoveries and worksheets use one allocation projection. Drafts say
  “Draft · preview”; generated says “Generated”; ended periods say
  “Ended · new period needed”.
- Round the monthly building total once and distribute residual cents
  deterministically; never show a negative or independently rounded RHP residual.
- One recovery row selects one cycle/as-of date. Show current and upcoming
  separately; label the column “Allocated to units” and identify the carrier.
- Unit-specific recovery lookups use `share.unit_id` from the service projection;
  a recovery cycle must never make the unit popout raise.
