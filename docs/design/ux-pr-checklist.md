# UX PR checklist

Use this for any PR that changes a screen, navigation, or workflow. A UX PR is not complete because the
new page renders; it is complete when the workflow and its record are coherent.

## Workflow

- [ ] Name the person, the outcome, the canonical screen and the route back.
- [ ] The screen contains the record's identity, state, local sections and primary action.
- [ ] Actions preserve the invoking context; cancel/error paths return to the same place.
- [ ] No primary navigation item points at an unmigrated legacy page.

## Records in context

- [ ] Opening a tenant from a property exposes lease, payments, documents, insurance, maintenance and
      history from the tenancy record.
- [ ] The contextual section and the global list reach the same record and action.
- [ ] Direct URLs and bookmarks are safe; server permissions are enforced.

## Retirement

- [ ] Add a row to `docs/design/ux-retirement-ledger.md` for every retired route, view, template,
      partial, CSS/JS rule, test or nav item.
- [ ] Delete retired templates/partials or redirect old routes with a test.
- [ ] Remove unused CSS/JS/tests; record retained code with a one-line reason.
- [ ] `tests/design/test_ux_retirement.py` passes.
