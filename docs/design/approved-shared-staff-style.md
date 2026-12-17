# Approved shared staff style

**Status:** approved December 2026. The Individual Tenancy reference in
[phase-1-individual-tenancy.md](phase-1-individual-tenancy.md) supersedes the earlier Shared tenancy
specimen. The token list in [rhp-shared.css](rhp-shared.css) is unchanged.

## Scope

- **Properties and Units:** adopt the approved shared typography, card surface/colour/shadow, approved
  page widths and shared surface styling. Keep the property-specific content that the review HTML
  omits: residential/commercial icons and accessible labels, the blue expense-recovery panel, NNN
  values/recovery table/actions, Edit property, Add unit, every expanded-card action, photos,
  disclosure controls, counts, empty states and all data.
- **Tenancy:** use the approved Phase 1 Individual Tenancy workspace identity, five tabs, persistent
  two-column term card, Overview cards, selected-bill facts, Recent activity and full section content.
  Keep the live app's edit/lifecycle actions, occupancy/account metadata, co-tenant roles,
  starting-account path and permissions; the review specimen is a style study, not a reason to remove
  them.
- **No new font:** system UI stack throughout; Georgia only for the R mark. No DM Sans or Segoe-only
  override. No copied `.rhp-review` wrapper or global reset. No global `h1`, `h2`, `article` or `button`
  overrides.

## Approved values

- Record name: system UI, weight 700, `clamp(30px, 4vw, 46px)`, 30px at 820px and below, line-height
  1.13, tracking -.03em.
- Card titles: 21px, bold, sentence case; 12px uppercase only for labels.
- Reading text 17px; rows/actions 16px; metadata and breadcrumbs 15px; labels 12px.
- Local tabs 17px, 16px below 760px; gaps 24px/18px; one wrapping group; 3px active underline.
- Headline financial figures 36px/31px/29px, system bold tabular, with cents; row values 16px.
- Cards: white, 12px radius, 24px desktop padding / 20px below 640px, approved border and shadow.
- Colors and bars are the tokens in [rhp-shared.css](rhp-shared.css). Keep occupancy, vacancy and
  out-of-service separate from financial and term roles. Use the approved focus ring.

## Tenancy decisions

- The identity keeps the lifecycle status pill in the hero, the existing occupancy/financial-account
  metadata line, the contact control, existing lifecycle actions and co-tenant roles. Remove only the
  redundant “Tenancy · Property” eyebrow.
- The term card stays two-column and runs on every tab. It shows the next verified rent change with
  date, signed delta and resulting amount; it does not invent one when none exists.
- Overview: Current agreement shows effective base rent, due day, current rent-period note, NNN, the
  selected bill’s unit-recovery/utility facts, the selected bill total, scheduled amounts when no bill
  exists, and Lease/Recoveries links. Rent & Payments shows Due now with its date, past due, one
  bill’s paid/remaining bar, credit applied as distinct from payments, prior-debt explanation when
  needed, and the local money link. Recent activity shows dated bill and payment events and links to
  History.
- Secondary financial facts (account balance, available credit, deposit held, payments received,
  latest-bill summary) move out of Overview but remain available in Rent & Payments/History.
- E3 adjustment UI is omitted until a verified chain exists; no synthetic selector, counts or links.
- The Tenancy directory stays untouched in this pass and existing E23 directory work is reported
  separately.

## Property-card radius

`.property-card` is **12px**, adopted 14 December 2026 to match record cards. It applies to both the
portfolio disclosure card and the static property page card; the photo, disclosure/chevron, content
and actions stay. The card surface colour/shadow is aligned; the radius is no longer pending.
