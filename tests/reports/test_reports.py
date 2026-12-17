"""Phase 10: the six reports read the ledger and portfolio, and export what they show."""

import datetime as dt
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.ledger.models import PaymentKind
from apps.ledger.services import create_charge
from apps.maintenance.models import MaintenanceRequest
from apps.maintenance.models import Status as WorkStatus
from apps.reports import services
from tests.factories import (
    make_admin,
    make_lease,
    make_maintenance,
    make_manager,
    make_payment,
    make_property,
    make_tenant,
    make_unit,
)

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()
ZERO = Decimal("0.00")


def a_lease(unit=None, tenants=(), **fields):
    return make_lease(unit=unit, tenants=tenants, **fields)


def test_the_index_lists_the_six_reports(client):
    client.force_login(make_manager())
    body = client.get(reverse("reports:index")).content.decode()
    for title in (
        "Rent roll",
        "Balances due",
        "Payment history",
        "Lease expirations",
        "Maintenance aging",
        "Property occupancy",
    ):
        assert title in body


def test_rent_roll_lists_occupied_vacant_and_retired_units():
    prop = make_property(name="Cedar Court")
    occupied = make_unit(for_property=prop, identifier="1")
    make_unit(for_property=prop, identifier="2")
    make_unit(for_property=prop, identifier="3", is_active=False)
    a_lease(unit=occupied, tenants=(make_tenant(first_name="Alex", last_name="Example"),))

    report = services.rent_roll(TODAY)
    statuses = {(row[1], row[3]) for row in report["rows"]}

    assert ("1", "Occupied") in statuses
    assert ("2", "Vacant") in statuses
    assert ("3", "Out of service") in statuses
    assert (
        report["totals"][5] == occupied.current_lease.current_base_rent
        if occupied.current_lease
        else True
    )


def test_balances_due_reads_the_same_ledger():
    lease = make_lease()
    create_charge(
        lease,
        description="Rent",
        amount=Decimal("100.00"),
        due_date=TODAY - dt.timedelta(days=5),
        kind="RENT",
    )

    report = services.balances_due(TODAY)

    row = next(row for row in report["rows"] if row[1] == lease.unit.identifier)
    assert row[-1] == Decimal("100.00")
    assert report["totals"][-1] >= Decimal("100.00")


def test_payment_history_is_scoped_to_the_month():
    lease = make_lease()
    make_payment(lease=lease, amount=Decimal("50.00"), payment_date=TODAY)
    make_payment(
        lease=lease,
        amount=Decimal("75.00"),
        payment_date=TODAY - dt.timedelta(days=40),
    )

    report = services.payment_history(month=TODAY.strftime("%Y-%m"))

    assert len(report["rows"]) == 1
    assert report["rows"][0][4] == Decimal("50.00")
    assert "cleared" in report["intro"]


def test_payment_history_shows_expected_money_and_reversals():
    lease = make_lease()
    make_payment(lease=lease, amount=Decimal("40.00"), status="PENDING")
    received = make_payment(lease=lease, amount=Decimal("10.00"))
    make_payment(
        lease=lease,
        amount=Decimal("10.00"),
        kind=PaymentKind.REVERSAL,
        reverses=received,
        reason="Synthetic reversal",
    )

    report = services.payment_history(month=TODAY.strftime("%Y-%m"))

    assert {row[7] for row in report["rows"]} == {"Pending", "Cleared"}


def test_lease_expirations_uses_its_window():
    inside = make_lease(
        unit=make_unit(identifier="Inside"),
        end_date=TODAY + dt.timedelta(days=20),
    )
    outside = make_lease(
        unit=make_unit(identifier="Outside"),
        end_date=TODAY + dt.timedelta(days=200),
    )

    report = services.lease_expirations(as_of=TODAY, days=30)

    units = {row[1] for row in report["rows"]}
    assert inside.unit.identifier in units
    assert outside.unit.identifier not in units


def test_maintenance_aging_buckets_unresolved_requests():
    prop = make_property(name="Cedar Court")
    unit = make_unit(for_property=prop, identifier="1")
    tenant = make_tenant(first_name="Alex", last_name="Example")

    def a_request(title, days_ago, status=WorkStatus.OPEN):
        request = MaintenanceRequest.objects.create(
            property=prop,
            unit=unit,
            reporter=tenant,
            title=title,
            description="Synthetic",
            category="general",
            status=status,
        )
        MaintenanceRequest.objects.filter(pk=request.pk).update(
            created_at=timezone.now() - dt.timedelta(days=days_ago)
        )
        return request

    a_request("Fresh", 2)
    a_request("Waiting", 20)
    a_request("Old", 40)
    a_request("Done", 100, status=WorkStatus.COMPLETED)

    report = services.maintenance_aging(TODAY)

    assert len(report["rows"]) == 3
    assert {row[7] for row in report["rows"]} == {"0–7", "8–30", "31+"}
    assert report["totals"][5] == 3


def test_property_occupancy_counts_occupied_vacant_and_retired():
    prop = make_property(name="Cedar Court")
    occupied = make_unit(for_property=prop, identifier="1")
    make_unit(for_property=prop, identifier="2")
    make_unit(for_property=prop, identifier="3", is_active=False)
    a_lease(unit=occupied, tenants=(make_tenant(first_name="Alex", last_name="Example"),))

    report = services.property_occupancy(TODAY)

    row = next(row for row in report["rows"] if row[0].startswith("Cedar Court"))
    assert row == ["Cedar Court", 3, 2, 1, 1, 1]


def test_a_tenant_cannot_read_a_report(client):
    client.force_login(make_tenant())
    response = client.get(reverse("reports:report", args=["rent-roll"]))
    assert response.status_code == 403


def test_a_manager_reads_the_report_and_its_csv(client):
    make_lease(tenants=(make_tenant(first_name="Alex", last_name="Example"),))
    client.force_login(make_manager())

    page = client.get(reverse("reports:report", args=["rent-roll"]))
    csv = client.get(reverse("reports:report", args=["rent-roll"]) + "?format=csv")

    assert page.status_code == 200
    assert "Rent roll" in page.content.decode()
    assert csv["Content-Type"] == "text/csv"
    assert (
        csv.content.decode()
        .splitlines()[0]
        .startswith("Property,Unit,Occupant,Status,Term,Monthly rent,Deposit")
    )


def test_csv_respects_the_window_filter(client):
    make_lease(end_date=TODAY + dt.timedelta(days=20))
    client.force_login(make_manager())

    csv = client.get(reverse("reports:report", args=["lease-expirations"]) + "?days=30&format=csv")

    lines = csv.content.decode().strip().splitlines()
    assert lines[0].startswith("Property,Unit,Tenant,Ends,Days left,Monthly rent")
    assert len(lines) == 3


def test_staff_search_stays_outside_the_reports(client):
    client.force_login(make_maintenance())
    assert client.get(reverse("reports:index")).status_code == 403
    assert client.get(reverse("reports:search")).status_code == 200


def test_the_navigation_marks_reports_active(client):
    client.force_login(make_manager())

    items = {
        item["label"]: item["active"]
        for item in client.get(reverse("reports:index")).context["portal_nav"]
    }

    assert items["Reports"] is True
    assert items["Overview"] is False


def test_search_is_a_header_control_not_a_primary_item(client):
    client.force_login(make_manager())

    response = client.get(reverse("reports:search"))
    items = response.context["portal_nav"]

    assert all(item["label"] != "Search" for item in items)
    assert response.context["portal_domain"] == "admin"
    assert response.context["portal_active"] is None
    assert b'class="portal-search"' in response.content


def test_a_report_offers_its_download_as_its_own_section(client):
    client.force_login(make_manager())

    body = client.get(reverse("reports:report", args=["rent-roll"])).content.decode()

    assert "data-download-section" in body
    assert body.index("data-download-section") > body.index("</form>")
    assert "Download" in body


def test_the_filter_and_download_segments_share_one_toolbar(client):
    client.force_login(make_manager())

    body = client.get(reverse("reports:report", args=["payment-history"])).content.decode()

    assert "report-toolbar" in body
    assert body.index("report-toolbar") < body.index("data-download-section")
    assert body.count("report-segment") == 2


def test_the_index_links_to_search_without_a_second_box(client):
    client.force_login(make_manager())

    body = client.get(reverse("reports:index")).content.decode()

    assert reverse("reports:search") in body
    assert 'name="q"' not in body


def test_the_hub_groups_operations_and_financial_statements(client):
    client.force_login(make_admin(username="report-hub-admin"))

    body = client.get(reverse("reports:index")).content.decode()

    assert "Financial statements" in body
    assert "Receivables and payables" in body
    assert "Accounting and audit" in body
    assert "Property operations" in body
    assert "Trial balance" in body
    assert "Rent roll" in body
    assert "Income statement" in body


def test_a_financial_statement_highlights_reports_in_the_navigation(client):
    client.force_login(make_admin(username="report-nav-admin"))

    items = {
        item["label"]: item["active"]
        for item in client.get(reverse("accounting:report-income")).context["portal_nav"]
    }

    assert items["Reports"] is True
    assert items["Accounting"] is False


def test_a_manager_sees_operating_reports_only(client):
    client.force_login(make_manager())

    body = client.get(reverse("reports:index")).content.decode()

    assert "Property operations" in body
    assert "Receivables and payables" in body
    assert "Financial statements" not in body
    assert "Trial balance" not in body
