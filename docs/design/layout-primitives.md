# Layout primitives: disclosures, rows and actions

These are the small, reusable rules that keep an RHP screen from moving under the reader, making a
row's values look randomly indented, or mixing two visual languages in one action group. They are
deterministic CSS and semantic HTML — not an AI layout engine and not per-page pixel fixes.

## 1. Local expansion is a disclosure, not navigation

An expand/collapse control changes only what is already on the page. It must not reload, change the URL,
or jump to a fragment. Use a native `<details>`/`<summary>` pair:

```html
<details class="navigator-units-details" {% if open %}open{% endif %}>
  <summary class="navigator-toggle">
    <span class="navigator-toggle-open">▸ Expand</span>
    <span class="navigator-toggle-close">▾ Collapse</span>
    Property name units
  </summary>
  <div class="navigator-units">…</div>
</details>
```

Rules:

- render both the closed and open content once in the document; let `open` decide what is visible;
- do not put `#property-<id>` on a toggle link — the browser will scroll that anchor;
- do not use a server round-trip for transient disclosure state;
- if a future control must remember state across navigation, update the URL with
  `history.replaceState` or persist it deliberately, not through an anchor hash;
- style the summary as a button-like row; remove the native marker consistently.

The property navigator now follows this. The old link round-tripped to a new URL ending
`#property-<pk>`, so the browser jumped to the property. The replacement expands downward in place and
keeps the scroll position unchanged.

## 2. Tabular rows get page-wide column tracks

`display: flex; justify-content: space-between` distributes **leftover** space between children. The
middle child's x position therefore changes with the width of the first and last children. That is why
the rent/status column looked randomly indented.

Use a grid with the same tracks on every row. The property workspace owns one shared token so separate
cards on the same page line up with each other:

```css
.properties-workspace {
  --workspace-row-columns: minmax(0, 1.25fr) minmax(0, .75fr) 12rem;
}
.workspace-row.workspace-row-grid {
  display: grid;
  grid-template-columns: var(--workspace-row-columns);
  gap: 20px;
  align-items: center;
}
.workspace-row-grid > :last-child { justify-self: end; text-align: right; }
```

Rules:

- use `.workspace-row-grid` for three-column informational rows;
- use a **fixed last track** (or a shared token), not `max-content`, when different cards need the middle
  column to start at the same place;
- set the token on the page/workspace that owns the comparison, not inline on each row;
- use `.rhp-table` for actual tables; use `.portfolio-grid`/`subgrid` where a shared parent owns the
  tracks;
- do not use free-space flex distribution for columns that readers compare down a page;
- below 1000px collapse the tracks to one column and let the row read top-to-bottom;
- keep the column structure in CSS, not in per-template inline styles.

## 3. Peer actions use one action bar

Actions that sit together and do the same kind of work must use the same primitive and the same button
variant. Do not put a button beside a plain inline link in one row.

```html
<div class="rhp-action-bar">
  <a class="rhp-btn rhp-btn-secondary" href="…">Lease workspace</a>
  <a class="rhp-btn rhp-btn-secondary" href="…">Lease ledger</a>
</div>
```

Rules:

- use `.rhp-action-bar` for a group of peer actions inside a card or section;
- use `.rhp-btn-primary` for one clear primary action per context and `.rhp-btn-secondary` for the
  others; do not mix `.rhp-btn` with `.rhp-link` in the same bar;
- reset form margins with `.rhp-action-bar > form { display:flex; margin:0; }`;
- keep the bar transparent; the card, not the action bar, is the surface;
- secondary hover in the bar is a neutral tint (`#f7faf8`), not a large green fill; preserve the
  visible focus ring and border.

The lease-ledger Actions card and account tenancy card both use this primitive. The prior tenancy card
mixed a secondary button with a plain link, and the ledger's group read like an unintended green panel
on hover.

## 4. Verification

- A rendered-HTML test asserts the disclosure markup exists and no `#property-` anchor is emitted
  (`tests/properties/test_operations_desk.py`).
- A rendered-HTML test asserts the tenancy card and ledger Actions card use `.rhp-action-bar` with
  matching button variants.
- Browser QA clicks a closed disclosure after scrolling, then asserts scroll position is unchanged.
- Browser QA measures the second and third column x-positions in the Occupants and Units cards; they
  must match within 1px.
- Browser QA checks the 390px layout has no horizontal page overflow.
- Screenshots: `docs/design/artifacts/ux-e18-review/properties-navigator-expanded.png`,
  `properties-column-alignment.png`, `tenancy-actions.png`, `ledger-actions.png`.

The point is a **shared primitive**: future list rows use the same grid instead of solving alignment
again, future disclosure controls use the same native pattern instead of inventing another anchor, and
peer actions use the same bar instead of a button/link mixture.

## 5. Accounting section switching

The accounting workspace (E20, [ADR-039](../decisions/ADR-039-accounting-workspace-and-reports.md)) is the
declared pattern for section switching: one canonical URL `/manage/accounting/?section=<name>` renders a
persistent header, section strip and the selected section; the strip is links with `aria-current="page"`,
never fake ARIA tabs, so it works without JavaScript. Six primary sections — Overview, Transactions, Vendor
bills, Banking, Bookkeeping, Tools — and the four Tools pages (Chart of accounts, Opening balances,
Accountant exports, Owner equity) keep **Tools** active, with a small tool sub-navigation. Old section URLs
and old `?section=` values redirect, keeping their query strings. Drill-downs and forms keep their own URLs
and render the same shell with the parent section marked. A new accounting section must render through the
shell rather than becoming another standalone page.

## 6. Workspace rows, metrics and the switch

The December 2026 workspaces add shared primitives rather than per-page flex rules:

- `.rhp-metric-grid` / `.rhp-metric` — the 2×2 owner overview and 4-up Operations strip. The grid stacks
  to one column on phones; amounts are tabular.
- `.rhp-attention-card` / `.rhp-rowline` — a titled attention or queue card with icon, main text, status
  badge and a chevron. Rows wrap on phones; the badge and chevron move under the text.
- `.rhp-switch` — the Business overview / Operations segmented control. It is links with
  `aria-current="page"`, not ARIA tabs; the stored landing preference is separate from the current view.
- `.rhp-badge` — text-labelled status with semantic variants; color never replaces the label.
- `.rhp-tenant-hero` — the forest bill card on the tenant home.

Business overview uses the spacious 2×2/attention layout; Operations uses the denser 4-up/queue layout.
Both share the same tokens, badges and record links. Tests render the classes; the visual review at 1440
and 500 widths is under `docs/design/artifacts/ux-2026-12/`.


## 7. Bar Form

A **Bar Form** is a contained segmented bar for countable items, such as property unit status or a
recovery allocation. It is not a full-width chart.

- one segment per item, with a small gap, so two vacant units are visibly two segments
- default width 190px; never full-width
- three-line hover/focus tooltip with a larger colored dot and one equal-sized count/label per status
- colors are set with `--bar-segment-color` / `--bar-dot-color`; width with `--bar-form-width`
- the bar carries an accessible summary and `aria-describedby`; the hint is not visible until hover/focus
- reuse `templates/components/bar_form.html` and the `.rhp-bar-form*` classes
- a circular version is a future **Pie Form**, not a variation of this primitive

The property card's occupied/vacant/out-of-service bar is the reference implementation.


## 8. Domain-band sidebar

The staff shell is one persistent sidebar with:

- a shared **Overview** item above the bands
- a green **Landlord** band: Properties, Tenancies, Rent & Payments, Maintenance, Inbox
- a blue **Business Operations** band: Banking, Recoveries, Accounting, Reports
- a neutral Settings popover in the footer
- global Search in the header

The destination route determines the page theme, header label and active item. The bands remain
visible as the user moves between domains. Do not add a second sidebar or a global purpose switch.
See [domain-navigation](domain-navigation.md) and ADR-046.

## 9. Tenancy identity and term meter

A tenancy is identified by its parties and location before its local sections. The shared workspace header
shows tenant names, property, unit, occupancy/account state, primary contact, the signed term and one next
provable event. A passed term on an ACTIVE tenancy is labelled **Review term**; the date bar never changes
occupancy.

The term meter is a single linear time measure. It is **not** a Bar Form: it has no countable segments,
no tooltip and no hover hint. Use an accessible progress role with start/end date labels. The directory
uses the same identity-first row and one next event per lease; it does not build a ledger per row.

Local sections are Overview, Lease, Rent & Payments, Documents and History, plus Move-out for ended
tenancies. Old section query values remain aliases. Directory, queue and unit origins are bounded query
state, never an arbitrary return URL. See [tenancy workspace](tenancy-workspace.md).

## 10. Approved shared staff style and record shell

The approved Phase 1 Individual Tenancy package and the shared staff tokens are implemented. See
[approved shared staff style](approved-shared-staff-style.md) and
[Phase 1 Individual Tenancy](phase-1-individual-tenancy.md).

- The top record navigation is `.property-detail-nav`: 15px, green links, wrap, margin `0 0 14px`,
  above the open identity. Do not use an in-page tab strip as a back link.
- Local tabs are `.rhp-record-tabs` at 17px (16px below 760px), gap 24px/18px, one group that wraps.
  Landlord records add no second tab strip. Blockers sit below the tabs.
- Record names use `.rhp-record-title` (system UI, 700, 30–46px, line 1.13, 30px at 820px and
  below). Card titles use `.rhp-record-heading` at 21px sentence case. Cards use `.rhp-card`.
  Reading text is 17/16/15px across body/rows/metadata; labels are 12px uppercase.
- No DM Sans; Georgia is reserved for the R brand mark. No new font download or review-wrapper reset.
- The shared 12px record-card radius is in use. `.property-card` adopted 12px on 14 December 2026
  for both the portfolio disclosure and static property card; the 14px baseline is superseded.
- Properties keeps the residential/commercial icons and accessible labels, blue recovery panel,
  NNN/recovery table and actions, Edit property/Add unit/expanded-card actions, photos, disclosure,
  counts, empty states and all data. These are part of the shared presentation, not omissions to
  copy from the review mockup.
- Tenancy follows the new approved Overview (term, current agreement, rent and payments, Recent
  activity), selected-bill facts, two-column term delta, restored Recent activity and no E3 UI.

## 11. Focus popouts

- Native `<dialog>` with `showModal()` is the modal focus card: the backdrop dims the page, focus is
  trapped, and the dialog returns focus to its trigger.
- Dismiss on the close control, Escape, and any click in the dim area. Outside-click detection uses the
  rendered card rectangle, not a CSS-only backdrop.
- Anchor a popover beside its trigger, clamped to the viewport and re-evaluated on resize/scroll. The
  reset removes the browser's auto margin, so a dialog without explicit positioning falls to the
  top-left.
- The Unit popout is a right-side sheet variant; the tenancy contact card is anchored beneath the
  contact button. Both share the modal dismissal and focus contract. Static/server-rendered details
  remain available without JavaScript.
