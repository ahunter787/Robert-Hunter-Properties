"""The tenancy workspace: five local sections, aliases and permission gates."""

from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from tests.factories import (
    make_charge,
    make_lease,
    make_maintenance,
    make_manager,
    make_tenant,
    make_unit,
)

pytestmark = pytest.mark.django_db


def test_tenancy_opens_on_overview_with_five_sections(client):
    client.force_login(make_manager())
    lease = make_lease(make_unit(), tenants=[make_tenant()])

    response = client.get(reverse("leases:lease-detail", args=[lease.pk]))

    assert response.context["lease_section"] == "overview"
    assert b"Current agreement" in response.content
    assert b'aria-label="Lease sections"' in response.content
    assert b"section=documents" in response.content
    assert b"section=money" in response.content
    for key in ("overview", "lease", "money", "documents", "history"):
        assert any(tab["key"] == key for tab in response.context["lease_tabs"])


def test_old_section_links_map_to_the_new_sections(client):
    client.force_login(make_manager())
    lease = make_lease(make_unit(), tenants=[make_tenant()])

    expected = {
        "ledger": ("money", ""),
        "terms": ("lease", "terms"),
        "rent": ("lease", "schedule"),
        "tenants": ("lease", "tenants"),
        "insurance": ("documents", "insurance"),
    }
    for old, (section, view) in expected.items():
        response = client.get(reverse("leases:lease-detail", args=[lease.pk]), {"section": old})
        assert response.status_code == 200
        assert response.context["lease_section"] == section
        assert response.context["lease_view"] == view


def test_the_ledger_route_defaults_to_money_but_keeps_an_explicit_section(client):
    client.force_login(make_manager())
    lease = make_lease(make_unit(), tenants=[make_tenant()])

    money = client.get(reverse("ledger:lease-ledger", args=[lease.pk]))
    terms = client.get(reverse("ledger:lease-ledger", args=[lease.pk]), {"section": "terms"})

    assert money.context["lease_section"] == "money"
    assert terms.context["lease_section"] == "lease"
    assert terms.context["lease_view"] == "terms"


def test_invalid_section_and_external_context_do_not_change_scope(client):
    client.force_login(make_manager())
    lease = make_lease(make_unit(), tenants=[make_tenant()])
    response = client.get(
        reverse("leases:lease-detail", args=[lease.pk]),
        {
            "section": "https://example.org/",
            "return": "https://example.org/",
            "q": "Studio",
            "status": "ACTIVE",
        },
    )
    assert response.context["lease_section"] == "overview"
    assert b"example.org" not in response.content
    assert all("q=Studio" in tab["url"] for tab in response.context["lease_tabs"])
    assert response.context["lease_back_url"].startswith(reverse("leases:lease-list"))


def test_origin_and_valid_filters_survive_local_navigation(client):
    client.force_login(make_manager())
    lease = make_lease(make_unit(), tenants=[make_tenant()])

    response = client.get(
        reverse("leases:lease-detail", args=[lease.pk]),
        {"from": "tenancies", "q": "Studio", "status": "ACTIVE", "page": "2"},
    )

    assert response.context["lease_origin"] == "tenancies"
    assert response.context["portal_active"] == "tenancies"
    assert "q=Studio" in response.context["lease_back_url"]
    assert all(
        "from=tenancies" in tab["url"] and "q=Studio" in tab["url"]
        for tab in response.context["lease_tabs"]
    )


def test_queue_origin_keeps_rent_and_payments_active_and_returns_to_the_queue(client):
    client.force_login(make_manager())
    lease = make_lease(make_unit(), tenants=[make_tenant()])

    response = client.get(
        reverse("leases:lease-detail", args=[lease.pk]),
        {"from": "queue", "arrears": "1", "property": str(lease.unit.property_id)},
    )

    assert response.context["portal_active"] == "rent-payments"
    assert response.context["lease_back_url"].startswith(reverse("ledger:overview"))
    assert "arrears=1" in response.context["lease_back_url"]
    assert f"property={lease.unit.property_id}" in response.context["lease_back_url"]


def test_unit_origin_returns_to_the_unit(client):
    client.force_login(make_manager())
    lease = make_lease(make_unit(), tenants=[make_tenant()])

    response = client.get(
        reverse("leases:lease-detail", args=[lease.pk]),
        {"from": "unit", "unit": str(lease.unit_id), "section": "money"},
    )

    assert response.context["lease_section"] == "money"
    assert response.context["lease_back_url"] == reverse(
        "portfolio:unit-detail", args=[lease.unit_id]
    )


@pytest.mark.parametrize("factory", [make_tenant, make_maintenance])
def test_non_managers_cannot_read_staff_lease_sections(client, factory):
    user = factory()
    client.force_login(user)
    lease = make_lease(make_unit())
    for section in ("overview", "lease", "money", "documents", "history"):
        response = client.get(reverse("leases:lease-detail", args=[lease.pk]), {"section": section})
        assert response.status_code == 403


def test_origin_survives_a_ledger_action_redirect(client):
    client.force_login(make_manager())
    lease = make_lease(make_unit(identifier="Studio 3"), tenants=[make_tenant()])
    make_charge(lease, amount=Decimal("100.00"), due_date=timezone.localdate())
    client.get(
        reverse("leases:lease-detail", args=[lease.pk]),
        {"section": "money", "from": "tenancies", "q": "Studio"},
    )

    response = client.post(
        reverse("ledger:payment-create", args=[lease.pk]),
        {
            "amount": "100.00",
            "payment_date": timezone.localdate().isoformat(),
            "method": "ACH",
            "status": "CLEARED",
            "external_reference": "",
            "notes": "",
        },
        follow=True,
    )

    assert response.status_code == 200
    assert response.context["lease_origin"] == "tenancies"
    assert response.context["portal_active"] == "tenancies"
    assert "q=Studio" in response.context["lease_back_url"]
    assert all(
        "from=tenancies" in tab["url"] and "q=Studio" in tab["url"]
        for tab in response.context["lease_tabs"]
    )


def test_queue_origin_and_filters_survive_a_ledger_action_redirect(client):
    client.force_login(make_manager())
    lease = make_lease(make_unit(), tenants=[make_tenant()])
    make_charge(lease, amount=Decimal("100.00"), due_date=timezone.localdate())
    client.get(
        reverse("leases:lease-detail", args=[lease.pk]),
        {
            "section": "money",
            "from": "queue",
            "arrears": "1",
            "property": str(lease.unit.property_id),
        },
    )

    response = client.post(
        reverse("ledger:payment-create", args=[lease.pk]),
        {
            "amount": "100.00",
            "payment_date": timezone.localdate().isoformat(),
            "method": "ACH",
            "status": "CLEARED",
            "external_reference": "",
            "notes": "",
        },
        follow=True,
    )

    assert response.status_code == 200
    assert response.context["lease_origin"] == "queue"
    assert response.context["portal_active"] == "rent-payments"
    assert "arrears=1" in response.context["lease_back_url"]
    assert f"property={lease.unit.property_id}" in response.context["lease_back_url"]


@pytest.mark.parametrize("section", ["overview", "lease", "money", "documents", "history"])
def test_the_term_card_is_present_on_every_local_section(client, section):
    client.force_login(make_manager())
    lease = make_lease(make_unit(), tenants=[make_tenant()])

    response = client.get(reverse("leases:lease-detail", args=[lease.pk]), {"section": section})

    assert b"tenancy-term-card" in response.content


def test_lease_and_documents_have_no_secondary_section_navigation(client):
    client.force_login(make_manager())
    lease = make_lease(make_unit(), tenants=[make_tenant()])

    lease_body = client.get(
        reverse("leases:lease-detail", args=[lease.pk]), {"section": "lease"}
    ).content.decode()
    documents_body = client.get(
        reverse("leases:lease-detail", args=[lease.pk]), {"section": "documents"}
    ).content.decode()

    assert 'aria-label="Lease views"' not in lease_body
    assert 'aria-label="Document views"' not in lease_body
    assert 'id="lease-schedule"' in lease_body
    assert 'id="lease-terms"' in lease_body
    assert 'id="lease-tenants"' in lease_body
    assert 'aria-label="Document views"' not in documents_body
    assert 'id="documents"' in documents_body
    assert 'id="insurance"' in documents_body


def test_old_subsection_links_focus_content_without_a_secondary_menu(client):
    client.force_login(make_manager())
    lease = make_lease(make_unit(), tenants=[make_tenant()])

    terms = client.get(reverse("leases:lease-detail", args=[lease.pk]), {"section": "terms"})
    insurance = client.get(
        reverse("leases:lease-detail", args=[lease.pk]), {"section": "insurance"}
    )

    assert terms.context["lease_focus"] == "terms"
    assert insurance.context["lease_focus"] == "insurance"
    assert b'data-tenancy-focus="terms"' in terms.content
    assert b'data-tenancy-focus="insurance"' in insurance.content


def test_tenancy_uses_the_properties_record_shell(client):
    client.force_login(make_manager())
    lease = make_lease(make_unit(), tenants=[make_tenant()])

    response = client.get(reverse("leases:lease-detail", args=[lease.pk]))
    body = response.content.decode()

    assert "green-workspace" in body
    assert "green-portfolio" in body
    assert "tenancy-workspace" in body
    assert 'class="property-detail-nav"' in body
    assert 'class="rhp-record-tabs"' in body
    assert 'class="rhp-record-title"' in body
    assert 'class="rhp-record-heading"' in body
    assert 'aria-label="Tenancy navigation"' in body
    assert 'aria-label="Lease sections"' in body
    assert 'class="rhp-section-tabs"' not in body


def test_activation_blocker_is_below_the_local_tabs(client):
    client.force_login(make_manager())
    lease = make_lease(
        make_unit(square_feet=1000),
        tenants=[make_tenant()],
        status="DRAFT",
        carries_nnn=True,
    )

    body = client.get(
        reverse("leases:lease-detail", args=[lease.pk]), {"section": "overview"}
    ).content.decode()

    tabs = body.index('aria-label="Lease sections"')
    blocker = body.index("Activation blocked.")
    term = body.index("tenancy-term-card")
    assert tabs < blocker < term
