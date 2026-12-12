"""The tenant's lease carries documents, insurance and history."""

import pytest
from django.urls import reverse

from tests.factories import make_lease, make_tenant, make_unit

pytestmark = pytest.mark.django_db


def test_the_tenant_lease_carries_documents_insurance_and_history(client):
    tenant = make_tenant(username="tenant-context", first_name="Ada", last_name="One")
    lease = make_lease(make_unit(identifier="Suite 4"), tenants=[tenant])
    client.force_login(tenant)

    body = client.get(reverse("tenancy:lease")).content.decode()

    assert "Documents" in body
    assert "Insurance" in body
    assert "History and messages" in body
    assert reverse("tenant_documents:list") in body
    assert reverse("tenant_insurance:insurance") in body
    assert reverse("tenant_timeline:timeline") in body
    assert reverse("tenant_communications:index") in body
    assert lease.unit.identifier in body


def test_the_tenant_home_links_to_the_contextual_record(client):
    tenant = make_tenant(username="tenant-home-context")
    make_lease(make_unit(identifier="Suite 5"), tenants=[tenant])
    client.force_login(tenant)

    body = client.get(reverse("accounts:home")).content.decode()

    assert "View statement" in body
    assert "AutoPay" in body
    assert reverse("tenancy:lease") in body
