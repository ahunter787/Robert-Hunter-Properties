---
name: bar-form
description: Use when the user asks for a "bar form" to represent counts or a small distribution. Render one segment per item, with a contained hover/focus hint showing colored dots and equal-sized labels/counts. Colors are definable per segment and per hint line. Do not confuse with the future Pie Form, which is circular.
---

# Bar Form

A **Bar Form** is the compact, contained segmented bar used on RHP property cards. It is for countable
items, not a full-width chart and not a decorative progress bar.

## Required behavior

- One segment per item: two vacant units are two separate vacant-colored segments. Do not collapse the
  same status into one proportional block.
- Keep it contained: default width `190px`, adapt down on small screens; never full-width.
- Segment thickness is fixed and rounded; adjacent segments have a small gap so they are individually
  countable.
- Show a three-line hover/focus hint:
  - one line per defined status/category
  - a colored dot (larger than the old legend dot) plus a label/count
  - every line uses the same text size and weight; no one-off emphasis
- The hint appears on hover **and** keyboard focus, and is hidden otherwise.
- The bar itself is not the only signal: give it an accessible `aria-label` summary and an
  `aria-describedby` pointing at the hint.
- Define colors with CSS custom properties:
  - `--bar-segment-color` for each segment
  - `--bar-dot-color` for each hint line
  - optional `--bar-form-width` on the wrapper

## Template

Use `templates/components/bar_form.html`:

```django
{% include "components/bar_form.html" with
  bar_id="occupancy-123"
  bar_label="2 vacant, 0 occupied, 0 out of service"
  bar_segments=segments
  bar_lines=lines
  only %}
```

- `bar_segments`: iterable of objects/dicts with `color`
- `bar_lines`: iterable with `count`, `label`, `color`
- `bar_id` must be unique on the page
- `bar_label` is the accessible summary

## CSS contract

Base classes:

```css
.rhp-bar-form
.rhp-bar-form-track
.rhp-bar-form-segment
.rhp-bar-form-hint
.rhp-bar-form-line
.rhp-bar-form-dot
```

Do not invent a page-specific bar when this primitive fits. Set colors per item/line via inline custom
properties; do not create a new stylesheet for each use.

## Property status example

The Properties card uses the same pattern with:

- green = occupied
- gold = vacant
- red (`#a51c38`) = out of service
- hover/focus lines: `Occupied`, `Vacant`, `Out of service`

The hint in the current property card is the reference behavior. The future **Pie Form** will be a
separate circular primitive; do not use the Bar Form skill for pie/circular requests.
