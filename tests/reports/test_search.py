"""Phase 10: staff search across the four domains, and its authorization."""

import pytest
from django.urls import reverse

from apps.reports import services
from tests.factories import (
    make_lease,
    make_maintenance,
    make_manager,
    make_property,
    make_tenant,
    make_unit,
)

pytestmark = pytest.mark.django_db


def test_a_short_term_searches_nothing():
    make_tenant(first_name="Alex", last_name="Example")
    assert services.search("a") == {
        "tenants": [],
        "properties": [],
        "units": [],
        "leases": [],
    }


def test_search_finds_a_tenant_by_name_email_or_username():
    tenant = make_tenant(first_name="Alex", last_name="Example", email="alex@example.com")

    for term in ("alex", "EXAMPLE", "alex@example.com", tenant.username):
        assert tenant in services.search(term)["tenants"]


def test_search_finds_a_property_by_name_city_or_street():
    prop = make_property(name="Cedar Court", street="44 Cedar Ave", city="Portland")

    assert prop in services.search("cedar")["properties"]
    assert prop in services.search("portland")["properties"]


def test_search_finds_a_unit_by_identifier_or_property_name():
    prop = make_property(name="Cedar Court")
    unit = make_unit(for_property=prop, identifier="Suite 9")

    assert unit in services.search("suite 9")["units"]
    assert unit in services.search("cedar")["units"]


def test_search_finds_a_lease_by_tenant_property_or_unit():
    tenant = make_tenant(first_name="Alex", last_name="Example")
    lease = make_lease(tenants=(tenant,), unit=make_unit(identifier="Studio A"))

    assert lease in services.search("example")["leases"]
    assert lease in services.search("studio a")["leases"]


def test_a_tenant_cannot_use_the_search(client):
    client.force_login(make_tenant())
    assert client.get(reverse("reports:search") + "?q=alex").status_code == 403


def test_staff_can_use_the_search(client):
    client.force_login(make_maintenance())
    response = client.get(reverse("reports:search") + "?q=alex")
    assert response.status_code == 200
    assert "Search" in response.content.decode()


def test_the_screen_links_to_the_record(client):
    tenant = make_tenant(first_name="Alex", last_name="Example")
    props = make_property(name="Cedar Court")
    lease = make_lease(tenants=(tenant,), unit=make_unit(for_property=props, identifier="Studio A"))
    client.force_login(make_manager())

    body = client.get(reverse("reports:search") + "?q=example").content.decode()

    assert reverse("manage:account-detail", args=[tenant.pk]) in body
    assert reverse("leases:lease-detail", args=[lease.pk]) in body
