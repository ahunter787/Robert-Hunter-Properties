# RHP domain navigation

## Decision for the harness

Use one persistent sidebar with two purpose-specific groups. Put **Landlord** in green at the top and **Business Operations** in blue below it. Keep both groups available throughout the staff portal, subject to access. Put one shared **Overview** entry above them. Its **Landlord | Business Operations** selector changes the Overview content and destinations. A sidebar link or a link inside a cross-domain card takes the user directly to its destination in either domain.

## Proposed sidebar

The staff sidebar has **10 primary destinations** for users who have access to all of them. Keep global Search in the header and use one **Settings** gear in the footer to open a neutral popover.

| Position | Section | Destinations in order |
| --- | --- | --- |
| Above the groups | Overview | **Overview**. Map the existing Today entry here if the two overlap. |
| Upper, green | Landlord | **Properties**, **Tenancies**, **Rent & Payments**, **Maintenance**, **Inbox** |
| Lower, blue | Business Operations | **Banking**, **Recoveries**, **Accounting**, **Reports** |

### Primary destinations

| Destination | Local views and work |
| --- | --- |
| Properties | Properties and units. Surface property documents, insurance, and activity on the property record. |
| Tenancies | Tenants and leases, with contacts and lease documents in context. |
| Rent & Payments | Tenant charges, balances, payments, and receipts. |
| Maintenance | Work orders and vendor contacts relevant to service work. |
| Inbox | **Messages** and **Announcements**, with audience selection and publishing access governed by existing permissions. |
| Banking | Bank accounts, cash position, deposits, settlements, and reconciliation. |
| Recoveries | NNN, utilities, and other expense recovery workflows. |
| Accounting | **Income & Expenses** is the default tab for users who can access it. Place **Journals**, **Chart of Accounts**, and **Close** alongside it as local tabs, shown by permission. If a user lacks Income & Expenses access, open their first permitted tab. |
| Reports | One home for reports and exports. Use contextual shortcuts from Accounting, Banking, and Recoveries to the relevant report. |

### Where the extra links go

| Existing sidebar item | New entry point |
| --- | --- |
| Documents | Put leases and tenant files under **Tenancies**, building documents under **Properties**, and bills and supporting records under **Accounting**. Put organization-wide templates in **Settings → Templates** if supported. If the current Documents page is a cross-record file browser, keep it reachable through the global Search interface or a **Browse documents** shortcut there. |
| People | Put tenants and household or lease contacts in **Tenancies**, work-order vendor contacts in **Maintenance**, and staff accounts and roles in **Settings → Tenant Accounts**. Preserve any existing general contact directory as a secondary destination reachable from global Search. Vendor bills remain in **Accounting**. |
| Timeline | Use **Activity** on the corresponding property, tenancy, or work order. If the existing Timeline aggregates operational events across properties, link to it from **Overview → View all activity**. Put any privileged system audit log under **Settings → Audit Log**. |
| Insurance | Show building policy and renewal information on the **Property** record and tenant coverage on the **Tenancy** record. Link the business premium expense to **Accounting → Income & Expenses**. If RHP has a portfolio-wide insurance register, link to it from the blue Overview. Use a blue link or summary for business policy records shown on a green property page. |
| Announcements | Use **Inbox → Announcements** to read and publish notices, with the current audience and permission rules. Put notification preferences in Settings. |
| Search | Move global Search to the header. Use its existing permission-filtered results and route users directly to the destination. |
| Team/settings | Open a neutral **Settings** popover from the footer gear. Suggested groups are **My Account**, **Notifications**, **Tenant Accounts**, and **Organization**, with **Templates** and **Audit Log** where supported. Selecting an entry opens the corresponding settings screen with its existing permissions. |

Map these entry points to existing views. Keep old links and bookmarks working by retaining their routes or redirecting them to the corresponding screen and tab. Preserve the record scope and route domain when adding secondary links. Keep broad views that already exist discoverable from the entry points above.

## What the colors mean

- Keep the upper sidebar green and the lower sidebar blue on every permitted staff route. Use separate background fills for the two bands. Let the groups size to their content and keep their order on desktop and in the mobile navigation drawer.
- Use the destination page’s domain to set its header label, active navigation item, and page-level accents. Keep global chrome and body surfaces quiet. Set the domain on each route or view so direct links, refresh, and browser history all resolve to the correct theme. Use neutral styling for shared Settings and global Search. When Search opens a result, apply the destination’s domain.
- A cross-domain module uses the color and label of the domain that owns its workflow. Inside a green page, a blue module can show a summary and an action that leads to Business Operations. Keep the page header and active sidebar item tied to the current page until the user follows the link.
- Label both groups and the current page’s domain in text. Use a distinct selected row treatment and `aria-current` where applicable. Color is a reinforcing cue.

## Overview behavior

- Robert opens into **Overview** by default. For the first visit, use the existing allowed Overview default. If the app has no default, the proposed fallback is Landlord when both views are available. Remember the last explicitly selected Overview view per user if the existing preference model supports it.
- The selector is local to Overview. Landlord shows tenant-facing work and green actions, such as **View properties** or **Review tenant payments**. Business Operations shows financial work and blue actions, such as **View bank accounts**, **Review recoveries** or **Open reports**.
- Set the Overview view explicitly in the destination URL or equivalent route state so links and browser history reopen the intended view. Direct trips to Banking, Properties or another page leave the saved Overview preference intact.
- Austin’s financial access remains scoped to **Operating** under the existing access model. Use the current server-side permissions for navigation entries, summary data, deep links and actions. Show the allowed view when only one Overview view is available.

## Crossover workflows

| Starting point | Action | Destination and context |
| --- | --- | --- |
| Green · Properties · 910 SE Stark | Open **Triple net** or **Utilities** inside the blue **Expense Recoveries** card | Blue · Recoveries, filtered to 910 SE Stark and the selected category. Carry a reporting period if one is already selected. Show the property name and applied filters on arrival. |
| Blue · Recoveries · 910 SE Stark | **View property** | Green · Properties at 910 SE Stark. Browser Back returns to the originating view with its filters or expansion when available. |
| Green · Rent & Payments · Tenant receipt | **View settlement** when a linked settlement exists and the user has access | Blue · Banking at the linked settlement. Keep the payment reference visible so the user can trace it back. |
| Blue · Recoveries · Posted tenant charge | **View tenant charge** when a linked charge exists and the user has access | Green · Rent & Payments at the existing charge or its tenant ledger. |

Example for the Properties page. Properties, units, tenants, leases and their editing actions stay in Landlord. The blue **Expense Recoveries** card is an authorized summary of work managed in Business Operations, such as the recovery categories and, where available, the RHP and tenant shares. Review allocations, source expenses, and reconciliation in Recoveries. A posted charge appears in the green tenant ledger through the existing relationship to the source record.

Open links in the same tab. Pass stable record IDs and supported filters so the destination can resolve the same property, unit, lease, or transaction. Use the existing lookups, accounting actions and permission checks.

## Review cases

- Open **Banking** directly from a green Properties page. The page header and selected item turn blue. The green section remains available for a direct return.
- Open **Overview**, select Business Operations, then choose **View bank accounts**. Banking opens in blue. Repeat from Landlord with **View properties** and verify the green destination.
- At 910 SE Stark, verify the blue recovery summary sits inside the green property page. Open **Triple net** and verify the blue Recoveries destination shows Stark and NNN scope. Verify **View property** and browser Back return to the corresponding context.
- Open a bookmarked business page after visiting Green Overview. Verify the bookmark opens the correct blue page and keeps the Green Overview preference.
- Verify each permitted role sees its available destinations. Open a restricted URL directly and check that the existing authorization rules apply. A cross-domain preview shows only data the role is allowed to see.
- Verify keyboard navigation and active labels in both bands. At narrow widths, keep the order and labels in a single navigation drawer.
- At full access, count one Overview destination, five green destinations, and four blue destinations. Search and the Settings gear appear as utility controls outside the primary list.
- Open **Accounting** and verify the landing tab respects access. Open a bookmark to Journals and verify the blue Accounting entry and Journals tab are selected. Follow a contextual report shortcut and verify the single Reports destination is selected.
- Open **Inbox → Announcements**, search for a known record, and open **Settings → Tenant Accounts**. Verify existing role restrictions and legacy links still resolve to the correct destinations.
