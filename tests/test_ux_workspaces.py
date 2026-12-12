"""December 2026 UX: explicit landing preference, owner/staff workspaces and the E19 boundary."""

import datetime as dt
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import LandingWorkspace
from apps.leases.models import LeaseStatus
from apps.ledger import deposits
from tests.factories import (
    make_admin,
    make_lease,
    make_manager,
    make_property,
    make_superadmin,
    make_unit,
)

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()


def _owner(**kwargs):
    kwargs.setdefault("username", "ux-owner")
    return make_superadmin(**kwargs)


def test_owner_business_preference_lands_on_the_business_overview(client):
    owner = _owner(landing_workspace=LandingWorkspace.BUSINESS)
    client.force_login(owner)

    response = client.get(reverse("manage:home"))

    assert response.status_code == 200
    assert response.context["workspace"] == "business"
    assert b"Business overview" in response.content
    assert b"Needs attention" in response.content
    assert b"Portfolio" in response.content


def test_the_operations_switch_does_not_change_the_landing_preference(client):
    owner = _owner(username="ux-switch-owner", landing_workspace=LandingWorkspace.BUSINESS)
    client.force_login(owner)

    switched = client.post(reverse("manage:workspace-switch", args=["operations"]))
    assert switched.status_code == 302
    response = client.get(reverse("manage:home"))

    assert response.status_code == 200
    assert response.context["workspace"] == "operations"
    owner.refresh_from_db()
    assert owner.landing_workspace == LandingWorkspace.BUSINESS


def test_a_manager_cannot_land_on_the_business_overview(client):
    manager = make_manager(username="ux-manager-home", landing_workspace=LandingWorkspace.BUSINESS)
    client.force_login(manager)

    response = client.get(reverse("manage:home") + "?workspace=business")

    assert response.status_code == 200
    assert response.context["workspace"] == "operations"
    assert b"Business overview" not in response.content


def test_only_the_owner_may_store_the_business_landing(client):
    manager = make_manager(username="ux-manager-pref")
    client.force_login(manager)

    denied = client.post(
        reverse("manage:home-preference"), {"workspace": LandingWorkspace.BUSINESS}
    )
    assert denied.status_code == 403

    saved = client.post(
        reverse("manage:home-preference"), {"workspace": LandingWorkspace.OPERATIONS}
    )
    assert saved.status_code == 302
    manager.refresh_from_db()
    assert manager.landing_workspace == LandingWorkspace.OPERATIONS


def test_owner_finances_is_read_only_and_owner_only(client):
    manager = make_manager(username="ux-finance-manager")
    client.force_login(manager)
    assert client.get(reverse("manage:finances")).status_code == 403

    owner = _owner(username="ux-finance-owner")
    client.force_login(owner)
    response = client.get(reverse("manage:finances"))
    assert response.status_code == 200
    assert b"Cash position" in response.content
    assert b"Tenant deposits held" in response.content


def test_manager_keeps_vendor_bills_but_not_company_accounting(client):
    manager = make_manager(username="ux-accounting-manager")
    client.force_login(manager)

    assert client.get(reverse("accounting:overview")).status_code == 403
    assert (
        client.get(reverse("accounting:overview") + "?section=journal", follow=True).status_code
        == 403
    )
    bills = client.get(reverse("accounting:bill-list"), follow=True)
    assert bills.status_code == 200
    assert b"Vendor bills" in bills.content

    admin = make_admin(username="ux-accounting-admin")
    client.force_login(admin)
    assert client.get(reverse("accounting:overview")).status_code == 200
    assert (
        client.get(reverse("accounting:overview") + "?section=journal", follow=True).status_code
        == 200
    )


def test_manager_reports_are_operating_only(client):
    manager = make_manager(username="ux-report-manager")
    client.force_login(manager)

    hub = client.get(reverse("reports:index"))
    body = hub.content.decode()
    assert "Property operations" in body
    assert "Financial statements" not in body
    assert client.get(reverse("accounting:report-income")).status_code == 403
    assert client.get(reverse("accounting:report-ar-aging")).status_code == 200

    admin = make_admin(username="ux-report-admin")
    client.force_login(admin)
    assert client.get(reverse("accounting:report-income")).status_code == 200
    assert "Financial statements" in client.get(reverse("reports:index")).content.decode()


def test_business_overview_empty_attention_state(client):
    owner = _owner(username="ux-empty-owner", landing_workspace=LandingWorkspace.BUSINESS)
    client.force_login(owner)

    body = client.get(reverse("manage:home")).content.decode()
    assert "Nothing needs your attention" in body
    assert "Routine work is in Operations" in body


def test_charge_draft_survives_the_evidence_upload(client):
    lease = make_lease(
        start_date=TODAY - dt.timedelta(days=200),
        end_date=TODAY - dt.timedelta(days=20),
    )
    lease.status = LeaseStatus.ENDED
    lease.ended_on = TODAY
    lease.end_reason = "END_OF_TERM"
    lease.save(update_fields=["status", "ended_on", "end_reason"])
    client.force_login(make_manager(username="ux-charge-manager"))

    response = client.post(
        reverse("ledger:post-tenancy-charge", args=[lease.pk]),
        {
            "action": "upload-evidence",
            "description": "Repair the damaged door",
            "amount": "450.00",
            "due_date": TODAY.isoformat(),
            "post_tenancy_reason": "DAMAGE",
            "lease_clause": "Section 12",
        },
    )

    assert response.status_code == 302
    assert "return=post-tenancy" in response["Location"]
    body = client.get(reverse("ledger:post-tenancy-charge", args=[lease.pk])).content.decode()
    assert "Repair the damaged door" in body
    assert "450.00" in body
    assert "Section 12" in body


def test_move_out_deposit_returns_to_move_out(client):
    lease = make_lease(
        start_date=TODAY - dt.timedelta(days=200),
        end_date=TODAY - dt.timedelta(days=20),
        deposit=Decimal("500.00"),
    )
    deposits.record(
        lease,
        kind="RECEIVED",
        amount=Decimal("500.00"),
        date=TODAY - dt.timedelta(days=200),
        actor=make_manager(username="ux-deposit-actor"),
    )
    lease.status = LeaseStatus.ENDED
    lease.ended_on = TODAY
    lease.end_reason = "END_OF_TERM"
    lease.save(update_fields=["status", "ended_on", "end_reason"])
    client.force_login(make_manager(username="ux-deposit-manager"))

    body = client.get(reverse("ledger:deposit", args=[lease.pk])).content.decode()
    assert "?origin=move-out" not in body  # the link carries origin, the page keeps it in its form

    response = client.get(reverse("ledger:deposit", args=[lease.pk]) + "?origin=move-out")
    assert response.status_code == 200
    assert "Move-out" in response.content.decode()


def test_the_workspace_stays_business_across_records(client):
    owner = _owner(username="ux-sticky-owner", landing_workspace=LandingWorkspace.BUSINESS)
    make_lease(make_unit(make_property(name="Sticky Court")))
    client.force_login(owner)

    home = client.get(reverse("manage:home"))
    assert home.context["workspace"] == "business"
    labels = [item["label"] for item in home.context["portal_nav"]]
    assert "Portfolio" in labels

    for url in (
        reverse("portfolio:property-list"),
        reverse("portfolio:property-detail", args=[make_property(name="Another Court").pk]),
        reverse("leases:lease-list"),
        reverse("reports:index"),
    ):
        response = client.get(url)
        assert response.status_code == 200, url
        assert response.context["workspace"] == "business", url
        assert "Portfolio" in [item["label"] for item in response.context["portal_nav"]], url


def test_switching_to_operations_renames_the_shell_and_persists(client):
    owner = _owner(username="ux-switch-sticky", landing_workspace=LandingWorkspace.BUSINESS)
    client.force_login(owner)
    assert client.get(reverse("manage:home")).context["workspace"] == "business"

    switched = client.post(reverse("manage:workspace-switch", args=["operations"]))
    assert switched.status_code == 302

    property_list = client.get(reverse("portfolio:property-list"))
    assert property_list.context["workspace"] == "operations"
    labels = [item["label"] for item in property_list.context["portal_nav"]]
    assert "Properties" in labels and "Portfolio" not in labels

    owner.refresh_from_db()
    assert owner.landing_workspace == LandingWorkspace.BUSINESS


def test_a_manager_cannot_switch_the_workspace(client):
    manager = make_manager(username="ux-manager-switch")
    client.force_login(manager)

    response = client.post(reverse("manage:workspace-switch", args=["business"]))
    assert response.status_code == 403
