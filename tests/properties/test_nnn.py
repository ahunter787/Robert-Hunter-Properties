"""Property-level annual NNN generation."""

import calendar
import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.leases.models import NnnRate
from apps.ledger.models import Charge
from apps.properties.models import (
    NnnRecipient,
    PropertyNnnPeriod,
    PropertyNnnShare,
)
from apps.properties.nnn import generate_nnn, preview_nnn
from tests.factories import make_lease, make_manager, make_property, make_tenant, make_unit

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()


def building():
    property_ = make_property(name="NNN Court")
    first = make_unit(property_, identifier="101", square_feet=1600)
    second = make_unit(property_, identifier="102", square_feet=1400)
    third = make_unit(property_, identifier="103", square_feet=1000)
    tenant = make_tenant(username="nnn-tenant")
    lease = make_lease(
        first,
        tenants=[tenant],
        carries_nnn=True,
        start_date=TODAY - dt.timedelta(days=500),
        end_date=TODAY + dt.timedelta(days=500),
    )
    make_lease(
        second,
        tenants=[make_tenant(username="nnn-tenant-2")],
        carries_nnn=True,
        start_date=TODAY - dt.timedelta(days=500),
        end_date=TODAY + dt.timedelta(days=500),
    )
    return property_, first, second, third, lease


def period_for(property_, **amounts):
    data = {
        "property_tax": Decimal("7000.00"),
        "insurance": Decimal("3000.00"),
        "cam_maintenance": Decimal("2000.00"),
    }
    data.update(amounts)
    return PropertyNnnPeriod(
        property=property_,
        period_start=TODAY.replace(month=12, day=1),
        period_end=TODAY.replace(year=TODAY.year + 1, month=11, day=30),
        **data,
    )


def test_preview_allocates_by_square_feet_and_vacancy(client):
    property_, first, second, third, lease = building()
    period = period_for(property_)
    preview = preview_nnn(
        property_,
        period_start=period.period_start,
        period_end=period.period_end,
        property_tax=period.property_tax,
        insurance=period.insurance,
        cam_maintenance=period.cam_maintenance,
    )
    assert preview.total == Decimal("12000.00")
    assert preview.total_square_feet == 4000
    assert preview.shares[0].monthly_amount == Decimal("400.00")
    assert preview.shares[1].monthly_amount == Decimal("350.00")
    assert preview.shares[2].recipient == NnnRecipient.RHP
    assert preview.shares[2].monthly_amount == Decimal("250.00")
    assert preview.rhp_monthly == Decimal("250.00")


def test_generate_creates_shares_and_lease_rates_without_charges():
    property_, first, second, third, lease = building()
    period = period_for(property_)
    period.full_clean()
    period.save()
    generate_nnn(period, actor=make_manager(username="nnn-manager"))
    assert PropertyNnnShare.objects.filter(period=period).count() == 3
    rate = NnnRate.objects.get(lease=lease)
    assert rate.monthly_amount == Decimal("400.00")
    assert rate.source_nnn == period
    assert not Charge.objects.filter(kind="NNN").exists()
    period.refresh_from_db()
    assert period.generated_at is not None
    with pytest.raises(ValidationError):
        generate_nnn(period)


def test_missing_square_footage_blocks_generation():
    property_ = make_property(name="No Sizes")
    make_unit(property_, identifier="A", square_feet=None)
    period = period_for(property_)
    period.save()
    with pytest.raises(ValidationError, match="square footage"):
        generate_nnn(period)


def test_nnn_worksheet_pages_and_generate(client):
    property_, _first, _second, _third, _lease = building()
    period = period_for(property_)
    period.full_clean()
    period.save()
    client.force_login(make_manager(username="nnn-ui-manager"))

    listing = client.get("/manage/business/nnn/", follow=True)
    assert listing.status_code == 200
    assert "Recoveries" in listing.content.decode()
    assert "NNN worksheets" in listing.content.decode()

    detail = client.get(f"/manage/business/nnn/{period.pk}/")
    assert detail.status_code == 200
    assert "Generate NNN" in detail.content.decode()

    response = client.post(f"/manage/business/nnn/{period.pk}/generate/")
    assert response.status_code == 302
    period.refresh_from_db()
    assert period.generated_at is not None
    assert not Charge.objects.filter(kind="NNN").exists()


def test_create_derives_december_to_november_from_the_year(client):
    property_, _first, _second, _third, _lease = building()
    client.force_login(make_manager(username="nnn-form-manager"))
    year = TODAY.year

    form_page = client.get(reverse("portfolio:nnn-create"))
    assert form_page.status_code == 200
    assert "NNN year" in form_page.content.decode()
    assert "Period start" not in form_page.content.decode()

    response = client.post(
        reverse("portfolio:nnn-create"),
        {
            "property": property_.pk,
            "nnn_year": year,
            "property_tax": "100240",
            "insurance": "6000",
            "cam_maintenance": "789",
            "note": "Owner-supplied figures",
        },
    )
    assert response.status_code == 302
    period = PropertyNnnPeriod.objects.get(property=property_, period_start=dt.date(year, 12, 1))
    assert period.period_end == dt.date(year + 1, 11, 30)
    assert period.total == Decimal("107029.00")


def test_a_draft_worksheet_can_be_edited(client):
    property_, _first, _second, _third, _lease = building()
    period = period_for(property_)
    period.full_clean()
    period.save()
    client.force_login(make_manager(username="nnn-edit-manager"))

    response = client.get(reverse("portfolio:nnn-update", args=[period.pk]))
    assert response.status_code == 200
    assert "NNN year" in response.content.decode()

    response = client.post(
        reverse("portfolio:nnn-update", args=[period.pk]),
        {
            "property": property_.pk,
            "nnn_year": period.period_start.year,
            "property_tax": "8000",
            "insurance": "3000",
            "cam_maintenance": "1000",
            "note": "Corrected before generation",
        },
    )
    assert response.status_code == 302
    period.refresh_from_db()
    assert period.total == Decimal("12000.00")
    assert period.note == "Corrected before generation"


def test_a_generated_worksheet_redirects_without_editing(client):
    property_, _first, _second, _third, _lease = building()
    period = period_for(property_)
    period.full_clean()
    period.save()
    generate_nnn(period)
    client.force_login(make_manager(username="nnn-locked-manager"))

    response = client.get(reverse("portfolio:nnn-update", args=[period.pk]))
    assert response.status_code == 302
    period.refresh_from_db()
    assert period.total == Decimal("12000.00")


def test_missing_square_footage_links_to_the_unit_editor(client):
    property_ = make_property(name="Fix Sizes")
    unit = make_unit(property_, identifier="No size", square_feet=None)
    period = period_for(property_)
    period.full_clean()
    period.save()
    client.force_login(make_manager(username="nnn-fix-manager"))

    body = client.get(reverse("portfolio:nnn-detail", args=[period.pk])).content.decode()
    assert f"/manage/units/{unit.pk}/edit/" in body
    assert "Record square footage for No size" in body


def test_unit_edit_returns_to_the_nnn_workspace(client):
    property_ = make_property(name="Return Sizes")
    unit = make_unit(property_, identifier="Return unit", square_feet=None)
    client.force_login(make_manager(username="nnn-return-manager"))
    next_url = "/manage/business/nnn/"

    response = client.post(
        reverse("portfolio:unit-update", args=[unit.pk]),
        {
            "property": property_.pk,
            "identifier": unit.identifier,
            "square_feet": "900",
            "next": next_url,
        },
    )
    assert response.status_code == 302
    assert response.url == next_url


def test_reset_then_regenerate_picks_up_a_later_nnn_lease():
    property_ = make_property(name="Later NNN")
    unit = make_unit(property_, identifier="Later suite", square_feet=1000)
    period = period_for(property_)
    period.full_clean()
    period.save()
    generate_nnn(period)
    assert period.shares.get().recipient == NnnRecipient.RHP
    assert not NnnRate.objects.filter(source_nnn=period).exists()

    make_lease(
        unit,
        carries_nnn=True,
        start_date=TODAY,
        end_date=TODAY + dt.timedelta(days=365),
    )
    from apps.properties.nnn import reset_nnn

    reset_nnn(period)
    period.refresh_from_db()
    assert period.generated_at is None
    assert not period.shares.exists()

    generate_nnn(period)
    share = period.shares.get()
    assert share.recipient == NnnRecipient.TENANT
    assert NnnRate.objects.filter(source_nnn=period).exists()


def test_reset_is_blocked_after_an_nnn_charge_exists():
    property_, _first, _second, _third, lease = building()
    period = period_for(property_)
    period.full_clean()
    period.save()
    generate_nnn(period)
    from apps.ledger.models import Charge, ChargeKind
    from apps.properties.nnn import nnn_charge_blocker

    Charge.objects.create(
        lease=lease,
        kind=ChargeKind.NNN,
        due_date=period.period_start,
        amount=Decimal("100.00"),
        description="NNN charge",
    )
    assert "already been charged" in nnn_charge_blocker(period)


def test_a_mid_month_lease_gets_a_partial_first_nnn_charge():
    property_ = make_property(name="Partial NNN")
    unit = make_unit(property_, identifier="Mid-month", square_feet=1000)
    lease = make_lease(
        unit,
        carries_nnn=True,
        rent_due_day=5,
        start_date=TODAY,
        end_date=TODAY + dt.timedelta(days=365),
    )
    period = period_for(property_)
    period.full_clean()
    period.save()
    rate = NnnRate.objects.create(
        lease=lease,
        effective_from=TODAY,
        monthly_amount=Decimal("1000.00"),
        source_nnn=period,
    )
    from apps.leases.models import FinancialCutover
    from apps.ledger.services import generate_charges, has_due_charges_to_post

    manager = make_manager(username="partial-nnn-manager")
    FinancialCutover.objects.get_or_create(
        id=1,
        defaults={
            "first_native_date": TODAY - dt.timedelta(days=1),
            "note": "Partial NNN test",
            "created_by": manager,
        },
    )

    assert has_due_charges_to_post(lease, through=TODAY) is True
    created = generate_charges(lease, through=TODAY)
    assert {charge.kind for charge in created} == {"RENT", "NNN"}
    last = TODAY.replace(day=calendar.monthrange(TODAY.year, TODAY.month)[1])
    days = (last - TODAY).days + 1
    rent = next(charge for charge in created if charge.kind == "RENT")
    nnn = next(charge for charge in created if charge.kind == "NNN")
    assert rent.due_date == TODAY
    assert rent.amount == (Decimal("1850.00") * days / Decimal(last.day)).quantize(Decimal("0.01"))
    assert nnn.due_date == TODAY
    assert nnn.amount == (Decimal("1000.00") * days / Decimal(last.day)).quantize(Decimal("0.01"))
    assert "partial month" in rent.description
    assert "partial month" in nnn.description
    assert rate.monthly_amount == Decimal("1000.00")


@pytest.mark.django_db(transaction=True)
def test_nnn_reset_and_charge_generation_cannot_diverge_concurrently(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    from time import sleep

    from django.db import close_old_connections, connections

    from apps.leases.models import Lease, LeaseStatus
    from apps.ledger.models import ChargeKind
    from apps.ledger.services import generate_charges
    from apps.properties.nnn import reset_nnn

    property_ = make_property(name="NNN race")
    unit = make_unit(property_, identifier="A", square_feet=1000)
    period = period_for(property_)
    period.full_clean()
    period.save()
    lease = make_lease(
        unit,
        carries_nnn=True,
        start_date=period.period_start,
        end_date=period.period_end,
        rent_due_day=1,
        status=LeaseStatus.ACTIVE,
    )
    generate_nnn(period)

    original_rate = Lease.current_nnn_rate
    rate_read = Event()
    release = Event()

    def slow_rate(self, *, today=None):
        value = original_rate(self, today=today)
        if not rate_read.is_set():
            rate_read.set()
            assert release.wait(timeout=10)
        return value

    monkeypatch.setattr(Lease, "current_nnn_rate", slow_rate)
    actor = make_manager(username="nnn-race-manager")

    def generate():
        close_old_connections()
        try:
            return generate_charges(lease, through=period.period_start, actor=actor)
        finally:
            connections.close_all()

    def reset():
        close_old_connections()
        try:
            reset_nnn(period, actor=actor)
            return None
        except ValidationError as error:
            return error
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        generated = pool.submit(generate)
        assert rate_read.wait(timeout=10)
        reset_result = pool.submit(reset)
        sleep(0.2)
        release.set()

    assert any(charge.kind == ChargeKind.NNN for charge in generated.result())
    assert isinstance(reset_result.result(), ValidationError)
    assert NnnRate.objects.filter(lease=lease, source_nnn=period).exists()
    assert Charge.objects.filter(lease=lease, kind=ChargeKind.NNN).exists()


def test_a_reset_is_visible_to_a_caller_with_a_warmed_rate_cache():
    property_ = make_property(name="NNN cache")
    unit = make_unit(property_, identifier="A", square_feet=1000)
    period = period_for(property_)
    period.full_clean()
    period.save()
    lease = make_lease(
        unit,
        carries_nnn=True,
        start_date=period.period_start,
        end_date=period.period_end,
        rent_due_day=1,
    )
    generate_nnn(period)
    assert lease.current_nnn_rate(today=period.period_start) is not None

    from apps.ledger.models import ChargeKind
    from apps.ledger.services import generate_charges
    from apps.properties.nnn import reset_nnn

    reset_nnn(period)
    created = generate_charges(lease, through=period.period_start)

    assert not any(charge.kind == ChargeKind.NNN for charge in created)


def test_property_total_includes_unassigned_space_in_nnn():
    property_ = make_property(name="910 SE Stark", rentable_square_feet=4900)
    make_unit(property_, identifier="Suite 1", square_feet=2800)
    make_unit(property_, identifier="Suite 2", square_feet=1700)
    period = period_for(property_, property_tax=4900, insurance=0, cam_maintenance=0)

    preview = preview_nnn(
        property_,
        period_start=period.period_start,
        period_end=period.period_end,
        property_tax=period.property_tax,
        insurance=period.insurance,
        cam_maintenance=period.cam_maintenance,
    )

    assert preview.total_square_feet == 4900
    assert preview.unassigned_square_feet == 400
    assert preview.shares[0].share_percent == Decimal("57.1429")
    assert preview.shares[1].share_percent == Decimal("34.6939")
    assert preview.rhp_monthly == Decimal("408.33")
