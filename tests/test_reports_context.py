"""Reports are an aggregate surface; search opens contextual records."""

import pytest
from django.urls import reverse

from tests.factories import make_lease, make_manager, make_property, make_tenant, make_unit

pytestmark = pytest.mark.django_db


def test_the_reports_hub_links_to_search_and_reports(client):
    client.force_login(make_manager(username="reports-context"))
    body = client.get(reverse("reports:index")).content.decode()
    assert "Reports" in body
    assert "Search records" in body
    assert reverse("reports:search") in body
    assert "Rent roll" in body


def test_search_opens_the_property_and_tenancy_records(client):
    property_ = make_property(name="Search Court")
    unit = make_unit(property_, identifier="Suite 9")
    tenant = make_tenant(username="search-context", first_name="Ada", last_name="Lovelace")
    lease = make_lease(unit, tenants=[tenant])
    client.force_login(make_manager(username="search-context-manager"))

    body = client.get(reverse("reports:search"), {"q": "Lovelace"}).content.decode()

    assert "Ada Lovelace" in body
    assert reverse("leases:lease-detail", args=[lease.pk]) in body
    assert "Search Court" in body or "Suite 9" in body
