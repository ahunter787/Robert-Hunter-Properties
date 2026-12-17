"""Regression contracts from the December 2026 E23 independent review."""

import datetime as dt
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.leases.models import Lease, LeaseStatus
from apps.ledger.models import ChargeKind
from apps.ledger.services import generate_charges
from apps.properties.models import PropertyNnnPeriod
from apps.properties.nnn import generate_nnn, preview_nnn
from apps.responsibilities.services import property_overview
from tests.factories import (
    make_cycle,
    make_lease,
    make_manager,
    make_property,
    make_responsibility,
    make_share,
    make_superadmin,
    make_tenant,
    make_unit,
)

pytestmark = pytest.mark.django_db
START = dt.date(2026, 12, 1)
END = dt.date(2027, 11, 30)
AMOUNTS = {
    "period_start": START,
    "period_end": END,
    "property_tax": Decimal("9000"),
    "insurance": Decimal("3000"),
    "cam_maintenance": Decimal("0"),
}


@pytest.fixture
def stark(client):
    actor = make_superadmin(username="audit-owner", is_team_member=True, is_owner=True)
    client.force_login(actor)
    prop = make_property(name="Audit Stark Court", rentable_square_feet=4900)
    unit_a = make_unit(prop, identifier="A", square_feet=2800)
    unit_b = make_unit(prop, identifier="B", square_feet=1700)
    lease = make_lease(
        unit_a,
        tenants=[make_tenant(username="audit-a")],
        carries_nnn=True,
        start_date=START,
        end_date=dt.date(2029, 1, 1),
    )
    period = PropertyNnnPeriod.objects.create(property=prop, **AMOUNTS)
    return actor, prop, unit_a, unit_b, lease, period


def test_later_nnn_lease_resolves_generated_share(stark):
    actor, _, _, unit_b, lease_a, period = stark
    generate_nnn(period, actor=actor)
    generate_charges(Lease.objects.get(pk=lease_a.pk), through=START, actor=actor)
    later = make_lease(
        unit_b,
        tenants=[make_tenant(username="audit-b")],
        carries_nnn=True,
        start_date=START,
        end_date=END,
        status=LeaseStatus.DRAFT,
    )

    from apps.leases.services import activate_lease

    activate_lease(later, actor=actor)
    later.refresh_from_db()
    assert later.status == LeaseStatus.ACTIVE
    assert later.nnn_rates.filter(source_nnn=period, monthly_amount=Decimal("346.94")).exists()
    assert later.charges.filter(kind=ChargeKind.NNN, amount=Decimal("346.94")).exists()


def test_nnn_activation_requires_unit_area():
    actor = make_superadmin(username="audit-area-owner")
    unit = make_unit(make_property(name="Audit Missing Area"), identifier="C", square_feet=None)
    lease = make_lease(
        unit,
        tenants=[make_tenant(username="audit-missing-area")],
        carries_nnn=True,
        start_date=START,
        end_date=END,
        status=LeaseStatus.DRAFT,
    )
    from django.core.exceptions import ValidationError

    from apps.leases.services import activate_lease

    with pytest.raises(ValidationError, match="square footage"):
        activate_lease(lease, actor=actor)
    lease.refresh_from_db()
    assert lease.status == LeaseStatus.DRAFT


def test_unit_popout_with_recovery_cycle(client):
    actor = make_superadmin(username="audit-popout-owner")
    client.force_login(actor)
    prop = make_property(name="Audit Popout Court")
    unit = make_unit(prop, identifier="1", square_feet=500)
    cycle = make_cycle(make_responsibility(prop), total_amount=Decimal("300"))
    make_share(cycle, unit, monthly_amount=Decimal("100"))
    url = reverse("portfolio:unit-popout", args=[prop.pk, unit.pk])

    response = client.get(url, headers={"HX-Request": "true"})

    assert response.status_code == 200
    assert b"$100.00" in response.content
    assert b"data-popout-close" in response.content


def test_draft_card_uses_preview_allocation(stark):
    _, prop, *_ = stark
    response = client_with_property(prop)

    body = response.content.decode()

    assert "Tenant $0.00 · RHP $1,000.00" not in body
    assert "Tenant $571.43" in body


def client_with_property(prop):
    from django.test import Client

    client = Client()
    client.force_login(make_superadmin(username="audit-card-owner"))
    return client.get(reverse("portfolio:property-list"))


def test_upcoming_recovery_reconciles(stark):
    _, prop, unit_a, *_ = stark
    start = (timezone.localdate() + dt.timedelta(days=60)).replace(day=1)
    cycle = make_cycle(
        make_responsibility(prop), starts_on=start, months=3, total_amount=Decimal("600")
    )
    make_share(cycle, unit_a, monthly_amount=Decimal("100"))

    row = next(row for row in property_overview(prop) if row.responsibility.label == "Water")

    assert row.next_cycle == cycle
    assert row.monthly_total == Decimal("200.00")
    assert row.monthly_total == row.allocated_monthly + row.landlord_monthly


def test_equal_units_round_to_one_monthly_total():
    prop = make_property(name="Audit Rounding", rentable_square_feet=3000)
    for i in range(3):
        unit = make_unit(prop, identifier=str(i), square_feet=1000)
        make_lease(unit, start_date=START, end_date=END, carries_nnn=True)
    amounts = {**AMOUNTS, "property_tax": Decimal("9000.12")}

    preview = preview_nnn(prop, **amounts)

    assert sum(row.monthly_amount for row in preview.shares) + preview.rhp_monthly == Decimal(
        "1000.01"
    )


def test_generated_worksheet_keeps_original_area(client, stark):
    actor, prop, _, _, _, period = stark
    generate_nnn(period, actor=actor)
    prop.rentable_square_feet = 5000
    prop.save(update_fields=["rentable_square_feet"])

    body = client.get(reverse("portfolio:nnn-detail", args=[period.pk])).content.decode()

    assert "500 sq ft" not in body
    assert "400 sq ft" in body
    assert "4,900 sq ft" in body or "4900 sq ft" in body


def test_generated_nnn_stops_after_source_period(stark):
    actor, _, _, _, lease, period = stark
    generate_nnn(period, actor=actor)
    lease = Lease.objects.get(pk=lease.pk)
    future = dt.date(2027, 12, 1)
    generate_charges(lease, through=future, actor=actor)

    assert not lease.charges.filter(kind=ChargeKind.NNN, due_date=future).exists()


def test_carry_forward_creates_reviewable_draft(client, stark):
    actor, prop, _, _, _, period = stark
    generate_nnn(period, actor=actor)

    response = client.post(reverse("portfolio:nnn-carry-forward", args=[period.pk]))

    assert response.status_code == 302
    next_period = PropertyNnnPeriod.objects.get(property=prop, period_start=dt.date(2027, 12, 1))
    assert next_period.carried_from == period
    assert next_period.generated_at is None
    assert next_period.property_tax == period.property_tax


def test_bill_form_tabs_target_accounting_workspace(client, stark):
    actor, *_ = stark
    path = reverse("accounting:bill-create")
    html = client.get(path).content.decode()
    target = f"{reverse('accounting:overview')}?section=journals"
    assert f'href="{target}"' in html
    result = client.get(target, follow=True)
    assert result.wsgi_request.resolver_match.view_name == "accounting:overview"


def test_operating_banking_hides_company_report_links(client):
    client.force_login(make_manager(username="audit-operating-bank", is_team_member=True))
    response = client.get(reverse("banking:index"))
    assert response.status_code == 200
    cash_flow = reverse("accounting:report-cash-flow")
    assert f'href="{cash_flow}"' not in response.content.decode()
    assert client.get(cash_flow).status_code == 403


def test_nnn_create_prefills_incoming_property(client, stark):
    actor, prop, *_ = stark
    response = client.get(reverse("portfolio:nnn-create") + f"?property={prop.pk}")
    assert response.status_code == 200
    assert response.context["form"].initial["property"] == prop


def test_add_unit_cancel_returns_to_source_property(client, stark):
    actor, prop, *_ = stark
    response = client.get(
        reverse("portfolio:unit-create"),
        {"property": prop.pk, "next": reverse("portfolio:property-detail", args=[prop.pk])},
    )
    assert response.status_code == 200
    assert (
        f'href="{reverse("portfolio:property-detail", args=[prop.pk])}"'
        in response.content.decode()
    )


def test_stale_nnn_edit_is_rejected(client, stark):
    import re

    actor, prop, *_ = stark
    period = PropertyNnnPeriod.objects.get(property=prop)
    path = reverse("portfolio:nnn-update", args=[period.pk])
    body = client.get(path).content.decode()
    match = re.search(r'name="version" value="([^"]+)"', body)
    assert match
    version = match.group(1)
    period.note = "changed by another request"
    period.save()

    response = client.post(
        path,
        {
            "property": prop.pk,
            "nnn_year": period.period_start.year,
            "property_tax": "9000",
            "insurance": "3000",
            "cam_maintenance": "0",
            "note": "stale save",
            "version": version,
        },
    )

    assert response.status_code == 200
    assert b"changed while you were editing" in response.content
