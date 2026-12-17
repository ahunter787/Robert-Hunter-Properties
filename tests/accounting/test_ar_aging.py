"""AR ageing: Summary and Detail at a chosen date (ADR-037).

The report must reconstruct the ledger as it stood, not as it stands: a payment applied
after the as-of date cannot reduce an older report, a charge due tomorrow is not open
today, an unverified opening balance is "Unknown" rather than invented into a bucket, and
open charges less unapplied receipts must equal the AR control account.
"""

import datetime as dt
import uuid
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounting import reports
from apps.ledger import aging
from apps.ledger.models import (
    ChargeKind,
    FundsApplication,
    RepaymentInstallment,
    RepaymentPlan,
)
from apps.ledger.services import create_charge, record_payment
from tests.factories import make_charge, make_lease, make_manager, make_tenant

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()
ZERO = Decimal("0.00")
_counter = 0


def manager():
    global _counter
    _counter += 1
    return make_manager(username=f"aging-manager-{_counter}")


def a_charge(lease, amount="100.00", days_ago=10, **fields):
    fields.setdefault("kind", ChargeKind.RENT)
    return create_charge(
        lease,
        description=fields.pop("description", "Rent"),
        amount=Decimal(amount),
        due_date=TODAY - dt.timedelta(days=days_ago),
        kind=fields.pop("kind", ChargeKind.RENT),
        **fields,
    )


def a_payment(lease, amount="40.00", days_ago=0):
    return record_payment(
        lease,
        amount=Decimal(amount),
        payment_date=TODAY - dt.timedelta(days=days_ago),
        method="CHECK",
        actor=manager(),
    )


def apply_to(lease, payment, charge, amount="40.00", created_at=None):
    application = FundsApplication.objects.create(
        lease=lease,
        source_payment=payment,
        target=charge,
        amount=Decimal(amount),
        created_by=manager(),
    )
    if created_at is not None:
        FundsApplication.objects.filter(pk=application.pk).update(created_at=created_at)
    return application


def test_bucket_boundaries_do_not_overlap():
    lease = make_lease()
    for days in (30, 31, 90, 91):
        a_charge(lease, days_ago=days)

    report = reports.ar_aging(TODAY)

    assert "91+" in report["buckets"]
    assert "90+" not in report["buckets"]
    by_days = {(TODAY - row.due_date).days: row.bucket for row in report["rows"]}
    assert by_days[30] == "1–30"
    assert by_days[31] == "31–60"
    assert by_days[90] == "61–90"
    assert by_days[91] == "91+"
    for name in ("1–30", "31–60", "61–90", "91+"):
        assert report["buckets"][name] == Decimal("100.00")
    assert report["buckets"]["current"] == ZERO


def test_a_charge_due_tomorrow_is_not_open_today():
    lease = make_lease()
    a_charge(lease, days_ago=-1)

    report = reports.ar_aging(TODAY)

    assert report["rows"] == []
    assert report["total"] == ZERO
    assert report["not_yet_due"] == Decimal("100.00")


def test_an_allocation_made_later_does_not_reduce_an_older_report():
    lease = make_lease()
    a_charge(lease, amount="100.00", days_ago=40)
    a_payment(lease, amount="40.00")

    yesterday = reports.ar_aging(TODAY - dt.timedelta(days=1))
    today = reports.ar_aging(TODAY)

    assert yesterday["total"] == Decimal("100.00")
    assert today["total"] == Decimal("60.00")
    assert today["buckets"]["31–60"] == Decimal("60.00")


def test_partial_payments_reduce_the_open_amount():
    lease = make_lease()
    a_charge(lease, amount="100.00", days_ago=10)
    a_payment(lease, amount="40.00")

    report = reports.ar_aging(TODAY)

    assert report["total"] == Decimal("60.00")
    assert report["rows"][0].open == Decimal("60.00")


def test_an_unapplied_receipt_is_shown_and_ties_to_the_control():
    lease = make_lease()
    a_charge(lease, amount="100.00", days_ago=10)
    a_payment(lease, amount="150.00")

    report = reports.ar_aging(TODAY)

    assert report["total"] == ZERO
    assert report["unapplied"] == Decimal("50.00")
    assert report["reconciliation"]["computed"] == Decimal("-50.00")
    assert report["reconciliation"]["ar_control"] == Decimal("-50.00")
    assert report["reconciliation"]["difference"] == ZERO


def test_unknown_aging_is_not_forced_into_a_bucket():
    lease = make_lease()
    make_charge(
        lease,
        amount=Decimal("80.00"),
        due_date=TODAY - dt.timedelta(days=200),
        kind=ChargeKind.OPENING,
        aging_unknown=True,
    )

    report = reports.ar_aging(TODAY)

    assert report["unknown"] == Decimal("80.00")
    assert report["buckets"]["91+"] == ZERO
    assert report["rows"][0].bucket == aging.UNKNOWN
    assert report["total"] == Decimal("80.00")


def test_a_repayment_plan_uses_its_installments_not_the_original_due_date():
    lease = make_lease()
    charge = make_charge(
        lease,
        amount=Decimal("300.00"),
        due_date=TODAY - dt.timedelta(days=200),
        kind=ChargeKind.OPENING,
        aging_unknown=True,
    )
    plan = RepaymentPlan.objects.create(
        lease=lease,
        charge=charge,
        first_due=TODAY - dt.timedelta(days=30),
        agreed_on=TODAY - dt.timedelta(days=40),
        agreement_source="Signed agreement",
        explanation="Three installments",
        reason="Starting debt",
        created_by=manager(),
        review_key=str(uuid.uuid4()),
    )
    RepaymentInstallment.objects.create(
        plan=plan,
        key=uuid.uuid4(),
        due_date=TODAY - dt.timedelta(days=30),
        amount=Decimal("100.00"),
    )
    RepaymentInstallment.objects.create(
        plan=plan,
        key=uuid.uuid4(),
        due_date=TODAY + dt.timedelta(days=10),
        amount=Decimal("200.00"),
    )

    report = reports.ar_aging(TODAY)

    assert report["unknown"] == ZERO
    assert report["buckets"]["1–30"] == Decimal("100.00")
    assert report["scheduled"] == Decimal("200.00")
    assert report["not_yet_due"] == ZERO


def test_summary_totals_equal_detail_totals():
    for _ in range(3):
        lease = make_lease()
        a_charge(lease, amount="100.00", days_ago=5)
        a_charge(lease, amount="50.00", days_ago=100)

    report = reports.ar_aging(TODAY)

    summary_total = sum((group.total for group in report["leases"]), ZERO)
    detail_total = sum((row.open for row in report["rows"]), ZERO)
    assert summary_total == detail_total == report["total"]


def test_filters_narrow_by_property_and_charge_type():
    lease = make_lease()
    a_charge(lease, amount="100.00", days_ago=5)
    a_charge(lease, amount="70.00", days_ago=5, kind=ChargeKind.MANUAL, description="Key")
    other = make_lease()
    a_charge(other, amount="30.00", days_ago=5)

    by_property = reports.ar_aging(TODAY, property=lease.unit.property)
    by_kind = reports.ar_aging(TODAY, kinds=[ChargeKind.MANUAL])

    assert by_property["total"] == Decimal("170.00")
    assert by_kind["total"] == Decimal("70.00")


def test_a_tenant_cannot_read_the_report(client):
    client.force_login(make_tenant())
    response = client.get(reverse("accounting:report-ar-aging"))
    assert response.status_code == 403


def test_the_screen_defaults_to_summary_and_links_both_views(client):
    lease = make_lease()
    a_charge(lease, days_ago=5)
    client.force_login(manager())

    response = client.get(reverse("accounting:report-ar-aging"))

    body = response.content.decode()
    assert response.status_code == 200
    assert "<details" in body
    assert 'aria-current="page"' in body
    assert "Unknown" in body
    assert "AR control (1200)" in body


def test_the_detail_view_lists_charges(client):
    lease = make_lease()
    a_charge(lease, days_ago=5, description="Rent for the month")
    client.force_login(manager())

    response = client.get(reverse("accounting:report-ar-aging") + "?view=detail")

    assert response.status_code == 200
    assert "Rent for the month" in response.content.decode()


def test_csv_respects_the_view_and_filters(client):
    lease = make_lease()
    a_charge(lease, amount="100.00", days_ago=5, description="Rent")
    a_charge(lease, amount="70.00", days_ago=5, kind=ChargeKind.MANUAL, description="Key")
    other = make_lease()
    a_charge(other, amount="30.00", days_ago=5)
    client.force_login(manager())

    summary = client.get(
        reverse("accounting:report-ar-aging"),
        {"format": "csv", "property": lease.unit.property.pk},
    )
    detail = client.get(
        reverse("accounting:report-ar-aging"),
        {"format": "csv", "view": "detail", "kind": ChargeKind.MANUAL},
    )

    assert summary["Content-Type"] == "text/csv"
    lines = summary.content.decode().strip().splitlines()
    assert lines[0].startswith("as_of,property,tenant,unit,current,1–30")
    assert len(lines) == 2
    detail_rows = detail.content.decode().strip().splitlines()
    assert "Key" in detail_rows[1]
    assert len(detail_rows) == 2


def test_a_withheld_deposit_applied_to_a_charge_is_not_rent_income_but_reduces_ar():
    from apps.ledger import deposits
    from apps.ledger.models import DepositKind

    lease = make_lease()
    a_charge(lease, amount="100.00", days_ago=10)
    deposits.record(
        lease, kind=DepositKind.RECEIVED, amount=Decimal("100.00"), date=TODAY, method="CHECK"
    )
    lease.status = "ENDED"
    lease.ended_on = TODAY
    lease.end_reason = "END_OF_TERM"
    lease.save(update_fields=["status", "ended_on", "end_reason"])
    withheld = deposits.record(
        lease,
        kind=DepositKind.WITHHELD,
        amount=Decimal("100.00"),
        date=TODAY,
        reason="Damage",
    )
    charge = lease.charges.get()
    FundsApplication.objects.create(
        lease=lease,
        source_deposit=withheld,
        target=charge,
        amount=Decimal("100.00"),
        created_by=manager(),
    )

    report = reports.ar_aging(TODAY)

    assert report["total"] == ZERO
    assert report["unapplied"] == ZERO
    assert report["reconciliation"]["ar_control"] == ZERO
    assert report["reconciliation"]["difference"] == ZERO


def test_the_summary_header_sits_with_its_rows(client):
    """The column header belongs to the same card and scroll region as the rows.

    It used to float above the cards, offset by the card padding, which is exactly the
    misalignment a reader sees when the headings do not sit over their figures.
    """
    lease = make_lease()
    a_charge(lease, days_ago=5)
    client.force_login(manager())

    body = client.get(reverse("accounting:report-ar-aging")).content.decode()
    body = body.split('id="main"', 1)[1]

    assert body.index("ar-aging-scroll") < body.index("ar-aging-labels") < body.index("<details")


def test_a_plan_whose_charge_is_posted_still_reconciles():
    lease = make_lease()
    charge = a_charge(lease, amount="300.00", days_ago=30)
    plan = RepaymentPlan.objects.create(
        lease=lease,
        charge=charge,
        first_due=TODAY - dt.timedelta(days=10),
        agreed_on=TODAY - dt.timedelta(days=20),
        agreement_source="Signed agreement",
        explanation="Two installments",
        reason="Agreed schedule",
        created_by=manager(),
        review_key=str(uuid.uuid4()),
    )
    RepaymentInstallment.objects.create(
        plan=plan,
        key=uuid.uuid4(),
        due_date=TODAY - dt.timedelta(days=10),
        amount=Decimal("100.00"),
    )
    RepaymentInstallment.objects.create(
        plan=plan,
        key=uuid.uuid4(),
        due_date=TODAY + dt.timedelta(days=20),
        amount=Decimal("200.00"),
    )

    report = reports.ar_aging(TODAY)

    assert report["buckets"]["1–30"] == Decimal("100.00")
    assert report["scheduled"] == Decimal("200.00")
    assert report["reconciliation"]["computed"] == Decimal("300.00")
    assert report["reconciliation"]["ar_control"] == Decimal("300.00")
    assert report["reconciliation"]["difference"] == ZERO
