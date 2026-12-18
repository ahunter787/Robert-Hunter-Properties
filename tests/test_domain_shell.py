"""The two-band staff shell, its destinations and cross-domain handoffs."""

import datetime as dt

import pytest
from django.urls import reverse

from apps.properties.models import PropertyNnnPeriod
from tests.factories import (
    make_admin,
    make_lease,
    make_manager,
    make_property,
    make_superadmin,
    make_tenant,
    make_unit,
)

pytestmark = pytest.mark.django_db

PRIMARY = [
    "Overview",
    "Properties",
    "Tenancies",
    "Rent & Payments",
    "Maintenance",
    "Inbox",
    "Banking",
    "Recoveries",
    "Accounting",
    "Reports",
]


def signed_in(client, user):
    client.force_login(user)
    return client


def test_full_access_sidebar_has_ten_primary_destinations(client):
    response = signed_in(client, make_admin()).get(reverse("manage:home"))
    body = response.content.decode()

    labels = [item["label"] for item in response.context["portal_nav"]]
    assert labels == PRIMARY
    assert response.context["portal_overview_item"]["active"] is True
    assert [group["title"] for group in response.context["portal_groups"]] == [
        "Landlord",
        "Business Operations",
    ]
    assert body.index("portal-nav-landlord") < body.index("portal-nav-business")
    assert 'aria-label="Primary"' in body


def test_manager_navigation_keeps_both_bands_and_read_only_banking(client):
    response = signed_in(client, make_manager()).get(reverse("manage:home"))

    labels = [item["label"] for item in response.context["portal_nav"]]
    assert labels == PRIMARY
    assert [group["title"] for group in response.context["portal_groups"]] == [
        "Landlord",
        "Business Operations",
    ]


def test_destination_owns_theme_and_active_item(client):
    admin = make_admin()
    signed_in(client, admin)

    cases = [
        ("portfolio:property-list", "portal-domain-landlord", "Properties"),
        ("leases:lease-list", "portal-domain-landlord", "Tenancies"),
        ("ledger:overview", "portal-domain-landlord", "Rent & Payments"),
        ("maintenance:list", "portal-domain-landlord", "Maintenance"),
        ("responsibilities:overview", "portal-domain-business", "Recoveries"),
        ("accounting:overview", "portal-domain-business", "Accounting"),
        ("reports:index", "portal-domain-business", "Reports"),
        ("banking:index", "portal-domain-business", "Banking"),
    ]
    for url_name, domain_class, active_label in cases:
        response = client.get(reverse(url_name))
        assert response.status_code == 200, url_name
        assert domain_class in response.content.decode(), url_name
        active = [item["label"] for item in response.context["portal_nav"] if item["active"]]
        assert active == [active_label], url_name


def test_overview_selector_sets_theme_and_direct_pages_keep_it(client):
    owner = make_admin()
    signed_in(client, owner)

    switched = client.get(reverse("manage:home") + "?workspace=business")
    assert switched.status_code == 302
    body = client.get(reverse("manage:home")).content.decode()
    assert "portal-domain-business" in body
    assert "Business overview" in body

    client.get(reverse("portfolio:property-list"))
    body = client.get(reverse("manage:home")).content.decode()
    assert "Business overview" in body


def test_search_is_in_the_header_and_settings_is_neutral(client):
    response = signed_in(client, make_manager()).get(reverse("manage:home"))
    body = response.content.decode()

    assert 'class="portal-search"' in body
    assert reverse("reports:search") in body
    assert "Search" not in [item["label"] for item in response.context["portal_nav"]]
    assert 'class="portal-settings"' in body
    assert "portal-settings-toggle" in body
    assert "portal-sidebar--split" in body
    settings_labels = [link["label"] for link in response.context["portal_settings_links"]]
    assert "My Account" in settings_labels
    assert "Tenant Accounts" in settings_labels

    search = client.get(reverse("reports:search"))
    assert search.status_code == 200
    assert "portal-domain-admin" in search.content.decode()
    assert 'class="portal-search"' in search.content.decode()


def test_sidebar_footer_follows_navigation_with_profile_and_settings(client):
    """The profile and Settings stay in the footer after the scrolling destination list."""
    response = signed_in(client, make_manager()).get(reverse("manage:home"))
    body = response.content.decode()

    nav_end = body.index("</nav>")
    footer_start = body.index('class="portal-utilities"')

    assert footer_start > nav_end
    footer = body[footer_start:]
    assert 'class="portal-account-summary"' in footer
    assert 'class="portal-settings"' in footer
    assert "portal-settings-menu" in footer
    assert "portal-account-summary--stacked" not in body


def test_long_staff_name_stacks_the_profile_photo_above_the_text(client):
    manager = make_manager(
        username="long-profile-name",
        first_name="Alexandria",
        last_name="Montgomery",
    )
    response = signed_in(client, manager).get(reverse("manage:home"))

    assert "portal-account-summary--stacked" in response.content.decode()


def test_banking_is_a_standalone_blue_page_and_is_admin_only(client):
    property_obj = make_property(name="Bank Court")
    make_unit(property_obj, identifier="1")

    signed_in(client, make_manager())
    manager_page = client.get(reverse("banking:index"))
    assert manager_page.status_code == 200
    assert b"Add a bank account" not in manager_page.content
    assert client.get(reverse("accounting:bank-create")).status_code == 403

    signed_in(client, make_admin())
    response = client.get(reverse("banking:index"))
    assert response.status_code == 200
    body = response.content.decode()
    assert "portal-domain-business" in body
    assert "Banking" in body
    assert 'aria-label="Accounting sections"' not in body


def test_recoveries_hub_carries_property_and_nnn_context(client):
    property_obj = make_property(name="Recovery Handoff Court")
    make_unit(property_obj, identifier="Suite 1")
    signed_in(client, make_admin())

    hub = client.get(
        reverse("responsibilities:overview"),
        {"property": property_obj.pk, "category": "nnn"},
    )
    assert hub.status_code == 200
    body = hub.content.decode()
    assert "Recovery Handoff Court" in body
    assert "NNN worksheets" in body
    assert "portal-domain-business" in body
    assert "View property" in body

    card = client.get(reverse("portfolio:property-detail", args=[property_obj.pk])).content.decode()
    assert f'href="/manage/recoveries/?property={property_obj.pk}"' in card
    assert f'href="/manage/recoveries/?property={property_obj.pk}&amp;category=nnn"' in card


def test_property_record_exposes_documents_insurance_and_activity(client):
    property_obj = make_property(name="Records Court")
    client.force_login(make_manager())

    body = client.get(reverse("portfolio:property-detail", args=[property_obj.pk])).content.decode()

    assert f'href="/manage/documents/?property={property_obj.pk}"' in body
    assert f'href="/manage/insurance/?property={property_obj.pk}"' in body
    assert f'href="/manage/timeline/?property={property_obj.pk}"' in body


def test_accounting_manager_tabs_are_permission_limited(client):
    signed_in(client, make_manager())
    body = client.get(reverse("accounting:overview")).content.decode()
    assert "Income &amp; Expenses" in body
    assert "Journals" not in body
    assert "Chart of Accounts" not in body
    assert client.get(reverse("accounting:overview") + "?section=journals").status_code == 403

    signed_in(client, make_admin())
    body = client.get(reverse("accounting:overview")).content.decode()
    for label in ("Income &amp; Expenses", "Journals", "Chart of Accounts", "Close"):
        assert label in body


def test_nnn_pages_mark_recoveries_active(client):
    property_obj = make_property(name="NNN Handoff Court")
    unit = make_unit(property_obj, identifier="Suite A", square_feet=1000)
    period = PropertyNnnPeriod.objects.create(
        property=property_obj,
        period_start=dt.date(2026, 12, 1),
        period_end=dt.date(2027, 11, 30),
    )
    signed_in(client, make_admin())

    response = client.get(reverse("portfolio:nnn-detail", args=[period.pk]))
    assert response.status_code == 200
    assert response.context["portal_active"] == "recoveries"
    assert "portal-domain-business" in response.content.decode()
    assert f"property={property_obj.pk}" in response.content.decode()
    assert unit.identifier


def test_old_recoveries_url_redirects_with_query(client):
    property_obj = make_property(name="Legacy Recovery Court")
    signed_in(client, make_admin())

    response = client.get(
        "/manage/responsibilities/",
        {"property": property_obj.pk, "category": "nnn"},
    )

    assert response.status_code == 302
    assert response.url.startswith("/manage/recoveries/?")
    assert f"property={property_obj.pk}" in response.url
    assert "category=nnn" in response.url


def test_business_overview_financial_link_lands_on_blue_banking(client):
    client.force_login(make_superadmin())
    client.get(reverse("manage:home") + "?workspace=business")

    body = client.get(reverse("manage:home")).content.decode()
    assert f'href="{reverse("banking:index")}"' in body
    assert "See financial overview" in body

    legacy = client.get(reverse("manage:finances"))
    assert legacy.status_code in (200, 302)
    if legacy.status_code == 200:
        assert legacy.context["portal_active"] == "banking"
        assert "portal-domain-business" in legacy.content.decode()


def test_bank_creation_is_blue_banking_not_accounting(client):
    client.force_login(make_admin())
    response = client.get(reverse("accounting:bank-create"))
    assert response.status_code == 200
    assert response.context["portal_active"] == "banking"
    assert response.context["portal_domain"] == "business"


def test_search_offers_people_and_documents(client):
    client.force_login(make_manager())
    body = client.get(reverse("reports:search")).content.decode()
    assert reverse("documents:list") in body
    assert reverse("contacts:person-list") in body


def test_tenant_bottom_navigation_marks_the_current_item(client):
    tenant = make_tenant(username="tenant-nav-active")
    make_lease(tenants=[tenant])
    client.force_login(tenant)

    home = client.get(reverse("accounts:home"))
    assert home.context["portal_active"] == "dashboard"
    assert b'aria-current="page"' in home.content

    announcements = client.get(reverse("tenant_communications:announcements"))
    assert announcements.context["portal_active"] == "communications"


def test_mobile_lists_use_the_stacked_projection(client):
    make_lease(tenants=[make_tenant(username="mobile-list-tenant")])
    client.force_login(make_manager())
    tenancies = client.get(reverse("leases:lease-list")).content.decode()
    accounts = client.get(reverse("manage:account-list")).content.decode()
    assert "tenancy-directory" in tenancies
    assert "tenancy-row" in tenancies
    assert "responsive-list-table" in accounts


def test_tenancy_archived_filter_is_preserved(client):
    tenant = make_tenant(username="tenant-archived-filter")
    lease = make_lease(tenants=[tenant], is_archived=True)
    client.force_login(make_manager())

    response = client.get(reverse("leases:lease-list"), {"archived": "1"})

    assert response.status_code == 200
    assert lease in response.context["leases"]
    assert "archived=1" in response.content.decode() or "Show archived" in response.content.decode()
