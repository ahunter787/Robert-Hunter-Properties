# ADR-046 — Domain-band navigation and cross-domain handoffs

**Status:** Accepted, 2026-12-14
**Context:** The E23 redesign split the application into a Landlord domain and a Business
Operations domain. The earlier shell used one green sidebar and a session landing preference,
which made Business Operations visually indistinct and forced a single navigation list to carry
every cross-domain entry.

## Decision

1. Use one persistent staff sidebar. Put **Overview** above two purpose-named groups:
   - **Landlord** (green): Properties, Tenancies, Rent & Payments, Maintenance, Inbox.
   - **Business Operations** (blue): Banking, Recoveries, Accounting, Reports.
2. Keep both groups available on every staff route where permission allows. A destination sets
   its page theme, header label and active item; there is no global purpose switch.
3. The Overview selector is local to Overview. It changes Overview content and its destination
   links, and is remembered for the session. Direct page visits do not change it.
4. Cross-domain modules take the colour of the workflow that owns them. A green property page may
   show a blue recoveries summary that hands off to blue Recoveries.
5. Recoveries is one destination for NNN and utilities. NNN no longer has a top-level entry.
6. Accounting has four local tabs: Income & Expenses, Journals, Chart of Accounts and Close.
   Banking and Reports are primary destinations, not Accounting tabs.
7. Search lives in the header. Settings lives in a neutral footer popover. Documents, People,
   Timeline, Insurance and Announcements move to contextual entry points and global Search.
8. Authorization stays server-side. Navigation only exposes destinations the user can actually
   open; team access does not silently grant company banking or the full books.

## Consequences

- The sidebar has ten primary destinations for full access and remains stable as users move
  between domains.
- Adding a destination means deciding its domain, its permission rule and its contextual entry
  point, not adding another row to a flat menu.
- The green property card and blue Recoveries/NNN pages must share stable record IDs and filters.
- Settings remains a neutral utility surface; it is not a third domain group.
