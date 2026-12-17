"""Overview and History read the existing ledger without inventing concessions."""

import datetime as dt
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.leases.models import LeaseStatus, LeaseTemplate
from apps.ledger.models import PaymentStatus
from apps.ledger.services import rent_due_dates
from tests.factories import (
    make_charge,
    make_lease,
    make_manager,
    make_payment,
    make_person,
    make_rent_period,
    make_responsibility,
    make_unit,
)

pytestmark = pytest.mark.django_db
TODAY = timezone.localdate()


def _lease(**kwargs):
    return make_lease(
        make_unit(),
        tenants=[make_person(first_name="Ada", last_name="Lovelace")],
        start_date=TODAY - dt.timedelta(days=40),
        end_date=TODAY + dt.timedelta(days=300),
        **kwargs,
    )


def test_overview_follows_the_approved_cards_and_keeps_secondary_money_in_the_tab(client):
    client.force_login(make_manager())
    lease = _lease()
    make_charge(lease, amount=Decimal("1800"), due_date=TODAY - dt.timedelta(days=10))
    make_payment(lease, amount=Decimal("500"), payment_date=TODAY - dt.timedelta(days=2))

    response = client.get(
        reverse("leases:lease-detail", args=[lease.pk]),
        {"section": "overview"},
    )
    body = response.content.decode()

    assert "Current agreement" in body
    assert "Rent &amp; Payments" in body
    assert "Recent activity" in body
    assert "Payment received" in body
    assert "bill added to account" in body
    assert body.index("Payment received") < body.index("bill added to account")
    assert "rhp-record-amount" in body
    assert "Account balance" not in body
    assert "Available credit" not in body
    assert "Deposit held" not in body
    assert "Payments received" not in body
    assert "Starting account" not in body

    money = client.get(
        reverse("leases:lease-detail", args=[lease.pk]),
        {"section": "money"},
    ).content.decode()
    assert "Available credit" in money
    assert "Deposit held" in money
    assert "Payments received" in money


def test_a_future_lease_has_terms_but_no_current_bill(client):
    client.force_login(make_manager())
    lease = make_lease(
        make_unit(),
        tenants=[make_person()],
        status=LeaseStatus.FUTURE,
        start_date=TODAY + dt.timedelta(days=20),
    )

    response = client.get(
        reverse("leases:lease-detail", args=[lease.pk]),
        {"section": "overview"},
    )
    body = response.content.decode()

    assert "Starting monthly base rent" in body
    assert "Nothing is due before the lease starts." in body


def test_contact_is_visible_and_dialog_markup_uses_real_contact_details(client):
    client.force_login(make_manager())
    tenant = make_person(
        first_name="Ada", last_name="Lovelace", email="ada@example.com", phone="512-555-0100"
    )
    lease = make_lease(make_unit(), tenants=[tenant])

    response = client.get(reverse("leases:lease-detail", args=[lease.pk]))
    body = response.content.decode()

    assert "Ada Lovelace" in body
    assert "data-contact-dialog" in body
    assert 'aria-controls="tenancy-contact"' in body
    assert 'aria-expanded="false"' in body
    assert 'aria-labelledby="tenancy-contact-title"' in body
    assert 'id="tenancy-contact-title"' in body
    assert "ada@example.com" in body
    assert "512-555-0100" in body


def test_history_starts_with_payments_in_descending_order_with_real_statuses(client):
    client.force_login(make_manager())
    lease = _lease()
    make_charge(lease, amount=Decimal("1800"), due_date=TODAY - dt.timedelta(days=20))
    make_payment(lease, amount=Decimal("200"), payment_date=TODAY - dt.timedelta(days=10))
    make_payment(
        lease,
        amount=Decimal("75"),
        payment_date=TODAY - dt.timedelta(days=2),
        status=PaymentStatus.PENDING,
    )

    response = client.get(
        reverse("leases:lease-detail", args=[lease.pk]),
        {"section": "history"},
    )
    body = response.content.decode()

    assert "Payment history" in body
    assert body.index("75.00") < body.index("200.00")
    assert "Pending" in body
    assert "Cleared" in body
    assert "Rent adjustment history" not in body
    assert "View bill &amp; payments" in body


def test_recoveries_offers_a_validated_return_to_the_tenancy(client):
    client.force_login(make_manager())
    lease = _lease()

    response = client.get(
        reverse("responsibilities:overview"),
        {
            "property": lease.unit.property_id,
            "return": "tenancy",
            "tenancy": lease.pk,
        },
    )

    assert response.status_code == 200
    assert b"Return to tenancy" in response.content


def test_recoveries_refuses_a_tenancy_from_another_property(client):
    client.force_login(make_manager())
    lease = _lease()

    response = client.get(
        reverse("responsibilities:overview"),
        {
            "property": make_unit().property_id,
            "return": "tenancy",
            "tenancy": lease.pk,
        },
    )

    assert response.status_code == 404


def test_a_draft_nnn_blocker_offers_the_next_places_to_go(client):
    client.force_login(make_manager())
    lease = make_lease(
        make_unit(square_feet=1000),
        tenants=[make_person()],
        status=LeaseStatus.DRAFT,
        carries_nnn=True,
    )

    response = client.get(reverse("leases:lease-detail", args=[lease.pk]))
    body = response.content.decode()

    assert response.context["activation_blocker"]
    assert "Activation blocked." in body
    assert "Open NNN worksheet" in body
    assert "Stage an explicit NNN amount" in body


def test_overview_uses_the_study_card_grid_and_keeps_the_term_card(client):
    client.force_login(make_manager())
    lease = _lease()

    body = client.get(
        reverse("leases:lease-detail", args=[lease.pk]),
        {"section": "overview"},
    ).content.decode()

    assert "tenancy-overview-grid" in body
    assert "tenancy-term-card tenancy-overview-wide" in body
    assert body.count("tenancy-overview-card") == 2
    assert body.count("tenancy-overview-wide") == 2
    assert "Latest bill" not in body


def test_current_agreement_shows_the_selected_bill_nnn_and_utilities(client):
    client.force_login(make_manager())
    lease = _lease(carries_nnn=True)
    responsibility = make_responsibility(lease.unit.property, label="Utilities")
    make_charge(lease, amount=Decimal("2113.00"), due_date=TODAY, description="Rent")
    make_charge(
        lease,
        amount=Decimal("305.52"),
        due_date=TODAY,
        kind="NNN",
        description="NNN",
    )
    make_charge(
        lease,
        amount=Decimal("92.04"),
        due_date=TODAY,
        kind="RESPONSIBILITY",
        description="Utilities",
        responsibility=responsibility,
    )
    make_payment(lease, amount=Decimal("1000.00"), payment_date=TODAY)

    body = client.get(
        reverse("leases:lease-detail", args=[lease.pk]),
        {"section": "overview"},
    ).content.decode()

    assert "Due on the 1st" in body
    assert "Triple net (NNN)" in body
    assert "$305.52" in body
    assert "Utilities this month" in body
    assert "$92.04" in body
    assert "$2,510.56" in body
    assert "$1,510.56" in body
    assert "Partly paid" in body
    assert "Current agreement" in body


def test_term_card_shows_the_next_change_delta_and_result(client):
    client.force_login(make_manager())
    lease = _lease(template=LeaseTemplate.STATED)
    due_dates = rent_due_dates(lease, through=lease.end_date)
    assert len(due_dates) >= 2
    make_rent_period(lease, effective_from=due_dates[0], amount=Decimal("1800.00"))
    make_rent_period(lease, effective_from=due_dates[1], amount=Decimal("2000.00"))

    body = client.get(
        reverse("leases:lease-detail", args=[lease.pk]),
        {"section": "overview"},
    ).content.decode()

    assert "Next rent change" in body
    assert "+$200.00 / month" in body
    assert "Base rent rises to $2,000.00" in body


def test_identity_keeps_roles_occupancy_account_metadata_and_contact_control(client):
    client.force_login(make_manager())
    lease = make_lease(
        make_unit(),
        tenants=[
            make_person(first_name="Ada", last_name="Lovelace", email="ada@example.com"),
            make_person(first_name="Grace", last_name="Hopper"),
        ],
        start_date=TODAY - dt.timedelta(days=40),
        end_date=TODAY + dt.timedelta(days=300),
    )

    body = client.get(reverse("leases:lease-detail", args=[lease.pk])).content.decode()

    assert "Ada Lovelace" in body
    assert "primary contact" in body
    assert "Grace Hopper" in body
    assert "tenant" in body
    assert "Occupancy: Active" in body
    assert "Financial account:" in body
    assert "data-contact-dialog" in body
