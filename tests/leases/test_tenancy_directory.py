"""The Tenancies directory is identity-first and does not build a ledger per row."""

import datetime as dt

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.leases.models import LeaseStatus
from tests.factories import make_lease, make_manager, make_person, make_unit

pytestmark = pytest.mark.django_db
TODAY = timezone.localdate()


def _login():
    manager = make_manager()
    return manager


def test_the_row_leads_with_identity_contact_and_one_next_event(client):
    client.force_login(_login())
    tenant = make_person(first_name="Ada", last_name="Lovelace", email="ada@example.com")
    unit = make_unit(identifier="Studio 3")
    lease = make_lease(
        unit,
        tenants=[tenant],
        start_date=TODAY - dt.timedelta(days=100),
        end_date=TODAY + dt.timedelta(days=265),
    )

    response = client.get(reverse("leases:lease-list"))
    body = response.content.decode()
    row = response.context["lease_rows"][0]

    assert row.lease == lease
    assert row.tenant_names == "Ada Lovelace"
    assert row.contact_name == "Ada Lovelace"
    assert row.contact_email == "ada@example.com"
    assert row.property_name == lease.unit.property.name
    assert row.unit_name == "Studio 3"
    assert row.rent_label == "Monthly base rent"
    assert row.next_event_label == "Term ends"
    assert "tenancy-row" in body
    assert "ada@example.com" in body


def test_a_future_lease_uses_starting_rent_and_a_start_event(client):
    client.force_login(_login())
    lease = make_lease(
        make_unit(),
        tenants=[make_person()],
        status=LeaseStatus.FUTURE,
        start_date=TODAY + dt.timedelta(days=20),
        monthly_rent=2100,
    )

    row = client.get(reverse("leases:lease-list")).context["lease_rows"][0]

    assert row.lease == lease
    assert row.status_label == "Upcoming"
    assert row.next_event_label == "Lease starts"
    assert row.rent_label == "Starting monthly base rent"
    assert row.rent_amount == 2100


def test_a_passed_active_term_is_a_review_not_an_automatic_end(client):
    client.force_login(_login())
    lease = make_lease(
        make_unit(),
        tenants=[make_person()],
        start_date=TODAY - dt.timedelta(days=400),
        end_date=TODAY - dt.timedelta(days=5),
    )

    response = client.get(reverse("leases:lease-detail", args=[lease.pk]))
    row = client.get(reverse("leases:lease-list")).context["lease_rows"][0]

    lease.refresh_from_db()
    assert lease.status == LeaseStatus.ACTIVE
    assert row.status_label == "Review term"
    assert row.term_passed is True
    assert b"Review the term" in response.content


def test_ended_open_and_settled_read_differently(client):
    client.force_login(_login())
    open_lease = make_lease(make_unit(), tenants=[make_person()], status=LeaseStatus.ENDED)
    settled = make_lease(make_unit(), tenants=[make_person()], status=LeaseStatus.ENDED)
    settled.account_status = "SETTLED"
    settled.settled_at = timezone.now()
    settled.save(update_fields=["account_status", "settled_at"])

    rows = client.get(reverse("leases:lease-list")).context["lease_rows"]
    by_pk = {row.lease.pk: row for row in rows}

    assert by_pk[open_lease.pk].status_label == "Ended · open account"
    assert by_pk[settled.pk].status_label == "Ended · settled"
    assert by_pk[open_lease.pk].next_event_label == "Move-out open"


def test_directory_query_count_does_not_grow_with_rows(client):
    client.force_login(_login())

    def count(leases):
        with CaptureQueriesContext(connection) as captured:
            response = client.get(reverse("leases:lease-list"))
        assert response.status_code == 200
        return len(captured)

    make_lease(make_unit(), tenants=[make_person()])
    one = count(1)
    for _ in range(9):
        make_lease(make_unit(), tenants=[make_person()])
    ten = count(10)
    for _ in range(15):
        make_lease(make_unit(), tenants=[make_person()])
    twenty_five = count(25)

    assert ten <= one + 2
    assert twenty_five <= one + 2


def test_active_tenancy_without_a_starting_account_reads_needs_setup(client):
    client.force_login(_login())
    lease = make_lease(
        make_unit(),
        tenants=[make_person()],
        start_date=TODAY - dt.timedelta(days=60),
        billing_start_date=None,
    )

    row = client.get(reverse("leases:lease-list")).context["lease_rows"][0]

    assert row.lease == lease
    assert row.needs_setup is True
    assert row.status_label == "Needs setup"
    assert row.next_event_label == "Starting account required"


def test_a_draft_term_meter_does_not_imply_elapsed_occupancy(client):
    client.force_login(_login())
    lease = make_lease(
        make_unit(),
        tenants=[make_person()],
        status=LeaseStatus.DRAFT,
        start_date=TODAY - dt.timedelta(days=100),
    )

    row = client.get(reverse("leases:lease-list")).context["lease_rows"][0]

    assert row.lease == lease
    assert row.term_progress == 0
    assert row.status_label == "Draft"
    assert row.next_event_label == "Activate when signed"
