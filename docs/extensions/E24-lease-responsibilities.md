# E24 — Lease Responsibilities (proposed extension)

**Status:** Discovery — future development; proposed only.
**Priority:** Future development
**Relationship:** Commercial Lease Study, E3, Properties, Maintenance, Documents and Expense Recoveries.
**Scope note:** This is a separate capability extension, not part of E3 implementation. It authorizes no schema, model, migration, screen, integration or automatic rule.

## Purpose

Establish an understandable, structured representation of landlord and tenant responsibilities under a lease.

Allow responsibilities to be established during lease preparation, revised through amendments and referenced throughout the tenancy.

## Initial UX direction

A three-column responsibility assignment interface:

1. Available responsibilities
2. RHP responsibilities
3. Tenant responsibilities

Support drag-and-drop and click-to-assign interaction. Support common responsibility suggestions and custom entries.

Individual responsibilities may contain additional requirements, approval conditions, explanatory text and references to the applicable lease provision.

## Intended integrations

- Lease creation
- Lease amendments
- Individual tenancy workspace
- Tenant portal
- Maintenance requests
- Documents
- Existing reviewed maintenance recharges

## Discovery questions

- Existing Responsibilities versus Expense Recoveries terminology, routes and model dependencies.
- Responsibility ownership and historical preservation.
- Shared and conditional responsibilities.
- Property and unit defaults versus signed lease terms.
- Maintenance request association.
- Tenant-facing responsibility reference.
- Existing financial recovery integration.
- Permissions and approval requirements.

## Boundaries

- No automatic determination of liability.
- No automatic charges, fines or penalties.
- No automatic enforcement of lease provisions.
- No replacement of the existing maintenance system.
- No generic contract rules engine.

Preserve signed historical agreements and existing financial records.

## Relation to E3

Lease Responsibilities remains outside E3 implementation and outside E3's approved first increment. Its discovery does not change E3's scope, work packages, permissions or first increment.

A signed agreement may eventually establish several types of change in one document — for example a revised rental amount, an additional room, a change in property-tax responsibility and a change in HVAC maintenance responsibility. E3's [amendment history](E3-lease-amendments-and-concessions.md) must be able to link future responsibility-change components to the same signed-agreement identity, evidence and dates without rewriting earlier history. That is a future seam only: E3 does not implement responsibility data, assignment, approvals, defaults, maintenance associations or automatic liability/charges.

No E24 implementation, migration, ticket slice or date is created by this discovery. The record was prepared on the E24 documentation branch and is now in `main`; that does not authorize implementation. The E3 first increment does not depend on E24.
