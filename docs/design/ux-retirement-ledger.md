# UX retirement ledger

Every UX PR records what it replaces. A row is required for each retired route, view, template, partial,
CSS/JS rule, test or navigation item. Retained legacy code needs an explicit reason.

| PR | Retired surface | Kind | Successor | Evidence |
|---|---|---|---|---|
| UX-1 | `templates/dashboard/home.html` | template | `templates/dashboard/operations_today.html` and `business_overview.html` | deleted; Today/Business tests |
| UX-1 | `templates/dashboard/_attention.html` | partial | `templates/dashboard/business_overview.html` | deleted; attention tests |
| UX-1 | old dashboard metric/attention CSS | CSS | `.rhp-metric`, `.rhp-attention-card`, `.rhp-rowline` | reference check; CSS build |
| UX-1 | old manager dashboard nav groups | navigation | Today / Portfolio / Tenancies / Rent & Payments / Expenses & Recoveries / Maintenance / Inbox | nav tests |
| UX-2 | `templates/management/properties_workspace.html` | shell | new `property_list.html`, `property_detail.html`, `unit_detail.html` | deleted; property/unit tests |
| UX-2 | `templates/management/property_navigator.html` | partial | property workspace | deleted; reference check |
| UX-2 | `templates/management/workspace_pagination.html` | partial | `templates/components/pagination.html` | deleted; reference check |
| UX-2 | `templates/management/property_list.html`, `property_detail.html`, `unit_detail.html`, `unit_list.html` | templates | new Portfolio, property, unit and directory templates | replaced in place; old markup removed |
| UX-2 | `templates/management/properties_workspace.html` | shell | `base.html` plus the new workspace templates | deleted; reference check |
| UX-2 | `All properties` / `All units` subnav | navigation | Portfolio hub and property workspace | nav tests |
| UX-3 | property/unit/legacy shell navigation surfaces | templates, navigation, tests | contextual Portfolio → Property → Unit → Tenancy workspaces | `tests/test_records_in_context.py`, `tests/design/test_ux_retirement.py` |
| UX-3 | old dashboard templates and legacy CSS | templates/CSS | Business overview, Today, `.rhp-metric` and `.rhp-rowline` | deleted; CSS build |
| UX-3 | `templates/management/lease_workspace.html` old property-style sidebar shell | shell | horizontal tenancy section strip + contextual sections | replaced; lease workspace tests |
| UX-3 | `Leases` list heading | label | `Tenancies` | updated list/tests |
| UX-4 | `templates/management/ledger_overview.html` old money table | template | Rent & Payments hub with contextual tenancy links | replaced in place; money tests |
| UX-4 | `templates/management/recovery_overview.html` old property-picker shell | template | Expenses & Recoveries hub with portfolio/property scope | replaced in place; recovery tests |
| UX-4 | `templates/management/ledger_lease.html` orphaned old money page | template | tenancy contextual ledger | deleted; reference check |
| UX-5 | `templates/maintenance/index.html` old queue rows | template | Maintenance work queue with contextual request links | replaced in place; maintenance tests |
| UX-5 | `templates/maintenance/detail.html` old properties-workspace shell | shell | request section strip + property/unit/tenancy context links | replaced in place; maintenance tests |
| UX-6 | tenant lease documents-only link | tenant UI | contextual documents, insurance and history cards | replaced; tenant context tests |
| UX-7 | `templates/reports/index.html` old card/max-width shell | template | Reports hub with shared search and scoped groups | replaced in place; report tests |
| UX-7 | `templates/reports/search.html` old search page | template | contextual search results | replaced in place; search tests |
| UX-7 | `templates/reports/report.html` old header shell | template | report page with shared toolbar/download | replaced in place; report tests |

## 2026-12-12 rollback — Properties and Units

The owner requested the **old Properties/Units screens** back. The following were restored from the
pre-UX-workflow commit and are no longer retired:

- `templates/management/properties_workspace.html`
- `templates/management/property_navigator.html`
- `templates/management/workspace_pagination.html`
- the old `property_list.html`, `property_detail.html`, `unit_list.html` and `unit_detail.html`

The UX-2 rows above are retained as project history; they no longer describe the current tree. Money,
Maintenance/Inbox, Tenant portal, Reports/Search, records-in-context tenancy sections and the sticky
workspace remain in place. The old property/unit screens are intentionally outside the current UX
redesign.
