# RHP Phase 1 | Individual tenancy workspace

**Start with one selected lease at `/manage/leases/<pk>/`.** Open Overview for that agreement. Phase 2 owns the directory at `/manage/leases/`. Phase 3 owns the portfolio payment queue.

## Reference package

- Open [Phase-1-Individual-Tenancy.html](Phase-1-Individual-Tenancy.html) in a browser. All styles, interactions and the property thumbnail are embedded. The sidebar and breadcrumb establish context. Production routing stays in RHP.
- [RHP-Shared.css](RHP-Shared.css) contains the approved tokens unchanged. It supersedes the earlier Georgia, Arial and Segoe-only tenancy styling. [Phase-1-Components.css](Phase-1-Components.css) shows how the standalone study consumes the variables. Both are already embedded in the HTML.
- Use the staff shell’s existing CSS entry point. Map these tokens to shared selectors or apply `.rhp-review` to the staff preview ancestor. Scope component bindings to the individual workspace when porting. The offline stylesheet uses broad element selectors for its isolated document. Do not import these globally into production. Preserve routes, permissions, forms and financial semantics.
- The numbered screenshots in `screens/` are reference renders at 1440 and 390 px. Base covers all five tabs. Extra shows the fictional E3 example, with collapsed and expanded History. The prototype selector, hash routes, mock contact and sample figures are for review only.

## Approved visual contract

| Element | Implementation |
| --- | --- |
| Record name | System UI, 700, clamp(30px, 4vw, 46px), 30px at 820px and below, line height 1.13, tracking −0.03em. Only the R mark uses Georgia. |
| Reading hierarchy | 21px bold sentence-case card titles, 17px body, 16px actions and rows, 15px metadata, 12px uppercase labels. |
| Navigation | 17px local tabs, 16px at 760px and below. Gaps 24px or 18px at 820px and below. Wrap one group. Use a 3px underline and bold active text. |
| Financial figures | System bold tabular numerals. Headline 36px, 31px at 1140px and below, 29px at 760px and below. Show cents. |
| Cards | White on #F4F4EF, #E0E6DF border, 12px corners and 24px padding, 20px below 640px. Use the shared shadow. |
| Colors | #163D31 headings, #26352E body, #52665D secondary, #22624E local links, #245988 Recoveries. Green sidebar #163D32 and blue #162F3D. |
| Money | #9C231C for amounts due and #1C6B45 for received amounts. Pair every financial color with text. Distinguish due today from past due. |
| Bar Form | 13px proportional meters with 4px gaps. Show dates or dollar labels. Term uses elapsed and track. Bill uses applied and remaining. Avoid a segment or gap for zero. |
| Responsive | Two summary cards side by side on desktop, stacked at 820px and below. Keep the approved application mobile navigation in production. The demonstration sidebar hides at 1000px. |

## Sample walkthrough

Open the plain scenario. Base rent is $2,113.00. The next scheduled amount is $2,197.52 on January 5, 2027. View bill & payments opens the same lease’s itemized account. The History section leads with payments and has no adjustments.

Switch to the E3 example. Base rent of $2,500.00 less $250.00 and $137.00 yields $2,113.00. On January 5 the $137.00 reduction expires and a 4% increase on $2,250.00 adds $90.00, for $2,340.00. Use View adjustment history to expand the chain directly, then open a supporting document record. Opening History normally leaves the chain collapsed. These hypothetical examples do not authorize a new concession engine.

## Implementation scope

Use the current worktree for existing code and behavior. This handoff supersedes prior individual workspace styling references.

## 1. Establish the boundary before editing

| Destination | Responsibility in this task |
|---|---|
| /manage/leases/<pk>/ · leases:lease-detail · LeaseDetailView | Primary target. One selected Lease, five local sections. |
| /manage/leases/ · leases:lease-list · LeaseListView | Phase 2. Leave the directory design, data query, controls, order, filters and pagination intact. Only correct an entry link if it explicitly forces the wrong destination. |
| /manage/ledger/leases/<pk>/ · ledger:lease-ledger · LeaseLedgerView | Preserve this financial deep link to the same account. Resolve directly to money. |
| /manage/ledger/ | Separate portfolio queue. Preserve layout and behavior. Keep its account entry and return path. |
| Unit popout and full Unit | Check two distinct links. Open tenancy leads to Overview. Open ledger leads to that lease’s Rent & Payments. No Unit redesign. |
| Tenant portal, lease creation, Recoveries and Accounting | Preserve existing workflows, access rules and destinations. No redesign. |

If work already changed the directory, identify those changes separately in the report. Preserve unrelated work and avoid destructive rollback. Leave directory changes out of this phase’s patch where practical. A list redesign alone completes none of Phase 1.

**First checkpoint.** Trace a real fixture through list → selection → detail → local money → return. Record the selected lease ID, resolved view, template and active sidebar item. Verify that changing the ID loads the other agreement even when both leases share a unit. Use a lease primary key throughout. Never select an account using only a person or unit.

## 2. Implementation starting points

The December E23 context pack showed these locations. Check the current branch for renames and already-completed work.

- apps/leases/views.py — LeaseDetailView supplies the selected lease, ledger, deposit, rent schedule, NNN history, transaction history and move-out context. Reuse its authorized data.
- apps/leases/workspace.py — sections_for and workspace_context. The old implicit default and fallback were ledger. Make ordinary detail land on Overview. Respect supported explicit sections and route-forced sections. Carry bounded return context including archived, which the supplied helper omitted.
- templates/management/lease_workspace.html — render the common identity before local navigation. Place the shared term card below the local navigation. Avoid duplicating headings inside section partials.
- templates/management/lease_detail.html — replace the ledger-first presentation and section-only identity. Preserve existing actions and conditional rendering. Reuse the financial content, financial history and move-out partials or current equivalents.
- apps/ledger/views.py — the supplied LeaseLedgerView inherits LeaseDetailView and forces ledger. Preserve that contract. Inspect shell active-item resolution for both URLs. Keep the same ledger derivation.
- templates/management/lease_list.html is the directory. Do not build these cards or tabs there.

## 3. One identity and five local sections

Render these elements once in this order for every section.

1. A return link to the validated source, with Tenancies as the fallback.
2. Property or unit thumbnail with fallback, tenant or business name from existing records, lifecycle status, linked property and unit, and contact control. Show available co-tenants and roles without inventing an organization or household. Use a unit/draft fallback if nobody is assigned. The contact control opens permitted details without dropping context.
3. Local tabs in order **Overview | Lease | Rent & Payments | Documents | History**. Use real links with the same lease ID, one current tab, keyboard focus, refreshable URLs and browser Back support.
4. Lease term card with start and end, elapsed bar, time remaining and next verified base-rent change including date, delta and resulting amount. Keep this card across all five tabs. Clamp the bar. Display upcoming, ended, draft and passed-term states accurately. Suppress unsupported forecasts. Use existing rent periods and local dates.
5. Content for the selected section. Keep state-changing and destructive actions within the appropriate task, with existing permissions and confirmations.

**Sidebar rule.** A user arriving through Tenancies stays in green Tenancies across all five local sections, including local Rent & Payments. A local tab never opens the portfolio queue. Entering a financial account from the portfolio queue preserves the Rent & Payments entry context and its return filters. A deliberate blue Recoveries link crosses to Business Operations for the same property and applicable category. Keep the global Overview selector out of this workspace.

Maintain existing links and bookmarks. The following mapping describes presentation. Retain current URL conventions where possible.

| Entry or old section | Expected destination |
|---|---|
| Bare detail or overview | Individual Overview |
| terms / rent / tenants | Lease, focused on terms / schedule / people respectively |
| ledger or dedicated ledger URL | Individual Rent & Payments, even after the default changes |
| documents / insurance | Documents, focused on the requested subsection |
| history | History, payments visible and adjustments collapsed |
| View adjustment history | History with the verified adjustment disclosure opened, scrolled into view and focused |
| move-out for an eligible ended tenancy | Preserve the existing contextual Move-out workspace and blockers |

The five tabs describe normal navigation. Retain contextual Move-out access. Preserve return state for search, status, expiration, archive, page and applicable queue filters plus existing financial sort/history options. Validate allowed values and destination type. Restore focus or scroll where practical. Navigation state grants no permissions.

## 4. Section requirements

### Overview · image 1

On desktop put Current agreement and Rent & Payments side by side below the term card. Stack them in the same order on mobile. Below them place verified rent adjustments when available, then recent activity.

- Current agreement leads with effective monthly base rent and due day. Show applicable NNN, unit recoveries and the selected bill total with a clear period. Use the actual bill when recorded. Label scheduled amounts separately when no bill exists. Link to Lease and scoped Recoveries.
- Rent & Payments leads with Due now and the relevant date. Show past due as a subset. The paid/remaining bar belongs to one identified bill. Use amounts applied to that bill. Keep credits applied distinct from payments. If prior debt makes account due now differ from bill remaining, label both and explain the difference. Link to local money.
- Recent activity uses dated, authorized events. View history opens ordinary History.
- Sample check only. $2,113.00 base + $305.52 NNN + $92.04 utilities = $2,510.56 billed. $1,000 applied leaves $1,510.56. On the due date in this example $0 is past due. Do not hardcode these values.

### Lease · image 2

Expose terms, parties and roles, dated rent schedule, current and next rent, NNN history and relevant edit actions. Keep charged-period locks, manual periods, schedule rules and existing lifecycle safeguards. Clearly distinguish scheduled changes from recorded charges. Do not implement a new amendment or renewal workflow.

### Rent & Payments · image 3

Use the full existing single-lease financial workspace. Keep itemized same-date bills, separate payments, corrections, pending states, held credit, deposit context, full transaction history and all authorized actions. The sample image illustrates hierarchy only. Do not remove controls or history omitted from the illustration. Reuse build_ledger, bill_history and persisted FundsApplication data or current equivalents. No duplicate balances, posting paths or automatic financial side effects from switching tabs.

### Documents · image 4

Keep existing lease files, insurance, upload, visibility, download and permission controls. Preserve links to specific records. Keep staff-only material private. An uploaded document alone does not establish a rent change.

### History · image 5

Show payment history first, newest first by default. Retain access to older records and distinguish received, expected, cancelled and reversed payments. Follow with the optional rent adjustment disclosure, then other activity. A payment can cover prior charges. Do not claim allocation to an individual period without evidence.

### Adjustments · conditional E3 boundary

- Without verified rent changes omit the summary, disclosure, count and links. Do not show an empty placeholder.
- With verified changes show a neutral comparison on Overview and Lease when a valid original baseline exists. History normally opens collapsed with a count. Its direct link expands the same disclosure. Manual expansion shows effective dates, changes, resulting amounts, any verified source links and separately labelled scheduled effects. Keep expired changes in history without applying them to current rent.
- If the existing data cannot support the chain, preserve available schedule and correction records, omit unsupported UI and report the exact gap for E3. Do not infer a concession from a short payment, correction or override. Do not fabricate links. No new E3 schema, write paths, annual NNN logic or ledger rules.
- The HTML sample selector and fictional adjustments demonstrate states for review. Never ship the selector, synthetic history, hardcoded contacts or placeholder controls.

## 5. Acceptance and regression checks

| Exercise | Pass condition |
|---|---|
| Open one result from a filtered directory | One agreement opens on Overview. No directory cards, search or portfolio totals inside it. Return restores the result set. |
| Open two agreements for the same physical unit | Correct parties, term, records and balance for each ID. No cross-lease data. |
| Visit every tab, refresh, use Back | Same identity, term and sidebar context. Exactly one local selection. |
| Follow old schedule, insurance, ledger and move-out links | Correct subsection and permissions survive. Ordinary detail and explicit money now have different landing content. |
| Compare local money and dedicated ledger | Same account, transactions and totals. Queue return works. |
| Draft and upcoming | Accurate terms and permitted controls. No misleading due amount or paid claim. |
| Missing starting account, missing NNN or empty ledger | Existing setup or exception path remains visible. No false paid-in-full or invented zero. |
| Passed term, ended/open and ended/settled | Passed term prompts review without auto-ending. Ended terms stay read-only. Open accounts retain allowed actions. Settlement locks remain. |
| History without and with verified changes | Absence, collapse, explicit expansion and focus behave as specified. Test the supported subset and report E3 gaps. |
| Mobile and access | At 390 and 320 px no page overflow. Long names, all tabs, controls and focus remain usable. Check permitted and denied roles on direct URLs. |

Update tests tied to the old implicit ledger landing so financial assertions still run on explicit money routes. Add a distinct bare-detail Overview assertion. Preserve all financial and authorization coverage. Run targeted tests, existing regression suite and project checks. Report actual results and any unrun checks.

## 6. Required proof of completion

Return the changed files, route-to-screen mapping, test results, deferred evidence gaps and screenshots from the running application using sample data. Capture the same selected agreement on all five desktop tabs and mobile Overview and History. Include one filtered return-path check and evidence the directory was left intact. List any incidental link-only changes separately. A directory screenshot cannot demonstrate that this task is complete.


## Offline reference verification

Chromium exercised all five sections in both scenarios at 1440, 1024, 820, 390 and 320 px. Checks covered the title size, card radius, overflow, selected sidebar item, persistent term, sample totals, contact and Recoveries dialogs, direct adjustment expansion and three document links. Application tests and production screenshots remain part of the engineering handoff.
