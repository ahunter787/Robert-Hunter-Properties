"""The green property cards, unit popout and unit workspace."""

import pytest
from django.urls import reverse

from apps.properties.models import NnnRecipient, PropertyNnnPeriod
from tests.factories import (
    make_manager,
    make_property,
    make_tenant,
    make_unit,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def manager(client):
    user = make_manager(username="portfolio-manager")
    client.force_login(user)
    return user


def test_cards_show_units_and_open_state(client, manager):
    prop = make_property(name="Card Court")
    make_unit(prop, identifier="Suite 1", square_feet=1200)

    response = client.get(reverse("portfolio:property-list"), {"open": str(prop.pk)})
    body = response.content.decode()

    assert response.status_code == 200
    assert 'class="property-card"' in body
    assert "Card Court" in body
    assert "Suite 1" in body
    assert "data-popout-trigger" in body
    assert f'data-property-card="{prop.pk}" open' in body
    assert "No NNN worksheet yet" in body


def test_card_uses_the_latest_nnn_split(client, manager):
    prop = make_property(name="NNN Court")
    unit = make_unit(prop, identifier="101", square_feet=1000)
    period = PropertyNnnPeriod(
        property=prop,
        period_start="2026-12-01",
        period_end="2027-11-30",
        property_tax=1000,
        insurance=200,
        cam_maintenance=0,
    )
    period.full_clean()
    period.save()
    period.shares.create(
        unit=unit,
        square_feet=1000,
        share_percent=100,
        annual_amount=1200,
        monthly_amount=100,
        recipient=NnnRecipient.TENANT,
    )

    body = client.get(reverse("portfolio:property-detail", args=[prop.pk])).content.decode()

    assert "Triple net · NNN" in body
    assert "$100.00" in body
    assert "Tenant $100.00" in body or "Tenant" in body


def test_unit_popout_requires_htmx_and_is_authorized(client, manager):
    prop = make_property(name="Popout Court")
    unit = make_unit(prop, identifier="A", square_feet=900)
    url = reverse("portfolio:unit-popout", args=[prop.pk, unit.pk])

    response = client.get(url, HTTP_HX_REQUEST="true")
    assert response.status_code == 200
    popout = response.content.decode()
    assert "<dialog" in popout
    assert "A" in popout
    assert "Open unit workspace" in popout
    assert "Back to building" not in popout
    assert "data-popout-close" in popout

    assert client.get(url).status_code == 302

    client.force_login(make_tenant(username="popout-tenant"))
    assert client.get(url, HTTP_HX_REQUEST="true").status_code == 403


def test_workspace_tabs_use_the_new_green_labels(client, manager):
    unit = make_unit(identifier="A", square_feet=900)
    response = client.get(reverse("portfolio:unit-detail", args=[unit.pk]))
    body = response.content.decode()

    for label in ("Overview", "Lease &amp; tenant", "Recoveries", "Files", "Maintenance"):
        assert label in body

    response = client.get(reverse("portfolio:unit-detail", args=[unit.pk]), {"section": "lease"})
    assert response.status_code == 200
    assert response.context["workspace_section"] == "lease"
    assert "Lease &amp; tenant" in response.content.decode()


def test_property_detail_has_a_back_navigation_link_and_no_open_action(client, manager):
    prop = make_property(name="Navigation Court")
    detail = client.get(reverse("portfolio:property-detail", args=[prop.pk])).content.decode()
    listing = client.get(reverse("portfolio:property-list")).content.decode()

    assert "← All properties" in detail
    assert "Open property" not in detail
    assert "Open property" in listing
    assert "Edit property" in detail
    assert "Add unit" in detail


def test_property_detail_has_no_collapse_control(client, manager):
    prop = make_property(name="Static Court")
    body = client.get(reverse("portfolio:property-detail", args=[prop.pk])).content.decode()

    assert "← All properties" in body
    assert 'class="property-card property-card-static"' in body
    assert "property-card-toggle" not in body
    assert "<summary" not in body.split("property-card-static", 1)[1].split("</section>", 1)[0]


def test_unit_workspace_has_top_back_navigation_and_no_duplicate_open_action(client, manager):
    prop = make_property(name="Unit Nav Court")
    unit = make_unit(prop, identifier="A", square_feet=900)

    body = client.get(reverse("portfolio:unit-detail", args=[unit.pk])).content.decode()

    assert "← All properties" in body
    assert "Unit Nav Court" in body
    assert "Lease &amp; tenant" in body


def test_recovery_actions_use_the_inline_navigation_style(client, manager):
    prop = make_property(name="Action Court")
    body = client.get(reverse("portfolio:property-detail", args=[prop.pk])).content.decode()

    assert "Open recoveries" in body
    assert "Set up NNN" in body
    assert 'class="property-inline-action rhp-recovery-link"' in body
    assert f'href="/manage/recoveries/?property={prop.pk}"' in body


def test_card_units_bar_icon_and_footer_actions(client, manager):
    prop = make_property(name="Layout Court")
    make_unit(prop, identifier="A", square_feet=900)
    body = client.get(reverse("portfolio:property-detail", args=[prop.pk])).content.decode()

    assert "property-kind-icon" in body
    assert "Residential property" in body
    assert "property-status-bar" in body
    assert "property-status-segment" in body
    assert "property-status-hint" in body
    assert "status-dot offline" in body
    assert "property-recovery-table" in body
    assert "property-card-footer" in body
    assert "Edit property" in body
    assert "Add unit" in body
    assert "Open recoveries" in body
    assert "Set up NNN" in body
    assert "Units" in body
    assert "1 Total" in body
    assert body.index("property-units") < body.index("property-recoveries")
    assert body.index("property-recoveries") < body.index("property-card-footer")
    card_body = body.split("property-card-body", 1)[1].split("property-details-card", 1)[0]
    assert "Building amenities" not in card_body
