"""The property is the information hub; a tenancy carries its own record."""

import pytest
from django.urls import reverse

from tests.factories import (
    make_lease,
    make_manager,
    make_property,
    make_tenant,
    make_unit,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def tenancy():
    property_ = make_property(name="Alder Commerce")
    unit = make_unit(property_, identifier="Suite 101")
    tenant = make_tenant(username="context-tenant", first_name="Ada", last_name="One")
    lease = make_lease(unit, tenants=[tenant])
    return property_, unit, tenant, lease


def test_a_property_opens_its_units_and_tenancies(client, tenancy):
    property_, unit, tenant, lease = tenancy
    client.force_login(make_manager(username="context-manager"))

    body = client.get(reverse("portfolio:property-detail", args=[property_.pk])).content.decode()

    assert "Alder Commerce" in body
    assert "Suite 101" in body
    assert "Ada One" in body
    assert reverse("leases:lease-detail", args=[lease.pk]) in body
    assert reverse("portfolio:unit-detail", args=[unit.pk]) in body
    assert "Open lease" in body


def test_a_tenancy_carries_its_documents_payments_insurance_and_history(client, tenancy):
    _property, _unit, _tenant, lease = tenancy
    client.force_login(make_manager(username="context-tenancy-manager"))

    body = client.get(reverse("leases:lease-detail", args=[lease.pk])).content.decode()

    assert "Documents" in body
    assert "Rent &amp; Payments" in body or "Rent & Payments" in body
    assert "History" in body
    assert "?section=documents" in body
    assert "?section=history" in body
    documents = client.get(
        reverse("leases:lease-detail", args=[lease.pk]), {"section": "documents"}
    ).content.decode()
    assert "Insurance" in documents
    insurance = client.get(
        reverse("leases:lease-detail", args=[lease.pk]),
        {"section": "documents", "view": "insurance"},
    ).content.decode()
    assert "Insurance" in insurance


def test_a_unit_opens_its_current_tenancy(client, tenancy):
    _property, unit, tenant, lease = tenancy
    client.force_login(make_manager(username="context-unit-manager"))

    body = client.get(reverse("portfolio:unit-detail", args=[unit.pk])).content.decode()

    assert "Ada One" in body
    assert "Open the lease" in body
    assert reverse("leases:lease-detail", args=[lease.pk]) in body
    assert reverse("portfolio:property-detail", args=[unit.property_id]) in body
