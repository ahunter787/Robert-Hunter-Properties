# Records belong in context

**Status:** central UX rule · applies to every screen and PR

A property is the information hub. Opening a tenant from a property must make that tenancy's lease,
payments, statements, deposit, documents, insurance, maintenance and history available from the tenancy
record itself. Staff must not leave the record, open a global Documents/Rent & Payments/Insurance module,
select the tenant again, and find the document.

## The contract

| Opened record | Must be available there | Canonical destination |
|---|---|---|
| Property | Units, tenancies, property money, recoveries, maintenance, documents, ownership (admin) | `/manage/properties/<pk>/` |
| Unit | Current/upcoming tenancy, maintenance, documents, photos | `/manage/units/<pk>/` |
| Tenancy | Lease, people, payments/statements, documents, insurance, maintenance, history, move-out | `/manage/leases/<pk>/` |
| Global list | Cross-property search/filtering | Links to the contextual record or its canonical action |

Both the contextual section and the global list must reach the **same row and the same action**. The
contextual page is not a second copy of the data; it is the same record with its context preserved.

## Anti-patterns

- A primary nav item that opens a legacy page which has not been migrated.
- "View documents" taking staff to a global list where they must find the tenancy again.
- A property page that lists a tenant but only links to a separate account page for the lease, documents,
  payments and insurance.
- Two screens that both edit the same record without one canonical action.
- A new shell or overlay PR that claims a workflow while leaving the old page as the destination.

## PR evidence

Every UX PR updates `docs/design/ux-retirement-ledger.md` and includes:

1. the entry point and canonical record;
2. the contextual sections and actions;
3. the global-list links that reach the same record;
4. the old page/route/template being retired or retained (with a reason);
5. tests for contextual access, return paths, permissions and the retired route.
