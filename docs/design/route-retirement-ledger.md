# E23 route retirement ledger

Each entry records a replacement, not just a deleted file.

| Old entry | New entry | Compatibility | Test |
| --- | --- | --- | --- |
| `/manage/business/nnn/` | Recoveries → NNN | 302 to `/manage/recoveries/?category=nnn`, preserving property | `test_nnn_worksheet_pages_and_generate` |
| `/manage/finances/` | Banking | 302 to `/manage/banking/` | `test_owner_finances_redirects_to_banking` |
| `/manage/workspace/<slug>/` | Overview selector | route removed; old partial removed | navigation tests |
| Accounting section overview | Income & Expenses | old `section=overview` aliases to the new tab | accounting workspace tests |
| Manual lease NNN rate | Generated worksheet | service refuses a date covered by a generated period; historical/manual rates stay | lease/NNN tests |
| Units directory | Properties → All units | preserved as secondary directory; Add unit Cancel returns to source | unit list tests |
| People directory | Search → Browse people | preserved as a secondary directory | Search tests |
| Team & Access label | Tenant Accounts | Settings link and page title renamed; Tenancies shortcut added | shell tests |

`portfolio:property-toggle-active` and `portfolio:property-delete` remain
restricted while their audit/Edit behavior is reconciled. Accounting aliases,
the Recoveries legacy redirect and the preview-only share POST remain compatibility
routes.
