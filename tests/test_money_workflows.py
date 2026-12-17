"""Money lists lead to the contextual tenancy, not a second copy of the workflow."""

from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from tests.factories import make_charge, make_lease, make_manager, make_property, make_unit

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()


def test_rent_and_payments_rows_open_the_tenancy_money_section(client):
    lease = make_lease(make_unit(identifier="Money Unit"))
    make_charge(lease, amount=Decimal("100.00"), due_date=TODAY)
    client.force_login(make_manager(username="money-list-manager"))

    body = client.get(reverse("ledger:overview")).content.decode()

    assert "Rent &amp; Payments" in body or "Rent & Payments" in body
    assert "Open tenancy" in body
    assert reverse("leases:lease-detail", args=[lease.pk]) + "?section=money&amp;from=queue" in body


def test_expenses_and_recoveries_offers_a_portfolio_and_a_property_scope(client):
    property_ = make_property(name="Recovery Hub Court")
    client.force_login(make_manager(username="recovery-hub-manager"))

    portfolio = client.get(reverse("responsibilities:overview")).content.decode()
    assert "Recovery Hub Court" in portfolio
    assert "Vendor bills" in portfolio
    assert "AP aging" in portfolio

    selected = client.get(
        reverse("responsibilities:overview"), {"property": property_.pk}
    ).content.decode()
    assert "Add expense recovery" in selected
    assert "expense recoveries" in selected.lower()
