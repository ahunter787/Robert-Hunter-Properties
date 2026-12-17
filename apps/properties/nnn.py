"""Property-level annual NNN: preview, generate and source documents."""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone

from apps.audit.models import AuditAction
from apps.audit.services import record as audit_record
from apps.leases.models import Lease, LeaseStatus
from apps.properties.models import NnnRecipient, Property, PropertyNnnPeriod, PropertyNnnShare

ZERO = Decimal("0.00")
CENT = Decimal("0.01")


class NnnUnitSizeError(ValidationError):
    """The property cannot be allocated until these units have square footage."""

    def __init__(self, units):
        self.units = units
        names = ", ".join(unit.identifier for unit in units)
        super().__init__(
            "Record square footage for every in-service unit before generating NNN: " + names
        )


@dataclass
class PreviewShare:
    unit: object
    lease: object | None
    square_feet: int
    share_percent: Decimal
    annual_amount: Decimal
    monthly_amount: Decimal
    recipient: str


@dataclass
class NnnPreview:
    property: Property
    period_start: object
    period_end: object
    total: Decimal
    total_square_feet: int
    unassigned_square_feet: int
    shares: list[PreviewShare]
    rhp_monthly: Decimal
    monthly_total: Decimal = ZERO


@dataclass
class NnnAllocation:
    """The one allocation answer a card, worksheet or Recoveries row may show."""

    period: PropertyNnnPeriod
    status: str
    tenant_monthly: Decimal
    rhp_monthly: Decimal
    monthly_total: Decimal
    total_square_feet: int | None
    unassigned_square_feet: int | None
    shares: list


def _active_units(property_obj):
    units = list(property_obj.units.filter(is_active=True).order_by("identifier"))
    if not units:
        raise ValidationError("This property has no in-service units.")
    missing = [unit for unit in units if not unit.square_feet]
    if missing:
        raise NnnUnitSizeError(missing)
    if sum(unit.square_feet for unit in units) <= 0:
        raise ValidationError("The property has no rentable square footage.")
    return units


def preview_nnn(
    property_obj, *, period_start, period_end, property_tax, insurance, cam_maintenance
):
    units = _active_units(property_obj)
    total = Decimal(property_tax) + Decimal(insurance) + Decimal(cam_maintenance)
    if total < ZERO:
        raise ValidationError("The NNN total cannot be negative.")
    unit_area = sum(unit.square_feet for unit in units)
    area = property_obj.total_square_feet or unit_area
    if area < unit_area:
        raise ValidationError(
            f"The units claim {unit_area:,} sq ft but the property total is "
            f"{area:,} sq ft. Raise the property total or reduce a unit."
        )
    unassigned = area - unit_area
    leases = list(
        Lease.objects.filter(
            unit__property=property_obj,
            status__in=[LeaseStatus.ACTIVE, LeaseStatus.FUTURE],
            start_date__lte=period_end,
            end_date__gte=period_start,
        ).select_related("unit")
    )
    target_monthly = (total / Decimal("12")).quantize(CENT, rounding=ROUND_HALF_UP)
    monthly_cents = int((target_monthly * 100).to_integral_value(rounding=ROUND_HALF_UP))
    # Allocate the rounded monthly amount once, then distribute the few residual
    # cents deterministically. This keeps every displayed line reconcilable.
    exact_cents = [
        (Decimal(monthly_cents) * Decimal(unit.square_feet) / Decimal(area)) for unit in units
    ]
    floor_cents = [int(value) for value in exact_cents]
    residual = monthly_cents - sum(floor_cents)
    order = sorted(
        range(len(units)),
        key=lambda index: (-(exact_cents[index] - floor_cents[index]), units[index].identifier),
    )
    for index in order[:residual]:
        floor_cents[index] += 1
    shares = []
    allocated = ZERO
    for index, unit in enumerate(units):
        current = next(
            (
                lease
                for lease in leases
                if lease.unit_id == unit.pk and lease.start_date <= period_start <= lease.end_date
            ),
            None,
        )
        if current is None:
            # A lease that starts during the period still owns the unit's NNN
            # share for the worksheet; the vacancy before its start is handled
            # as a partial first month when charges are raised.
            current = next((lease for lease in leases if lease.unit_id == unit.pk), None)
        share = (Decimal(unit.square_feet) / Decimal(area) * 100).quantize(Decimal("0.0001"))
        monthly = (Decimal(floor_cents[index]) / Decimal("100")).quantize(CENT)
        annual = (monthly * Decimal("12")).quantize(CENT)
        recipient = NnnRecipient.TENANT if current and current.uses_nnn else NnnRecipient.RHP
        if recipient == NnnRecipient.TENANT:
            allocated += monthly
        shares.append(
            PreviewShare(
                unit=unit,
                lease=current,
                square_feet=unit.square_feet,
                share_percent=share,
                annual_amount=annual,
                monthly_amount=monthly,
                recipient=recipient,
            )
        )
    rhp = target_monthly - allocated
    return NnnPreview(
        property=property_obj,
        period_start=period_start,
        period_end=period_end,
        total=total.quantize(CENT),
        total_square_feet=area,
        unassigned_square_feet=unassigned,
        shares=shares,
        rhp_monthly=rhp,
        monthly_total=target_monthly,
    )


def allocation_for_period(period: PropertyNnnPeriod, *, preview=None) -> NnnAllocation:
    """Return the one allocation view a surface should display for this period."""
    if period.generated_at is None:
        preview = preview or preview_nnn(
            period.property,
            period_start=period.period_start,
            period_end=period.period_end,
            property_tax=period.property_tax,
            insurance=period.insurance,
            cam_maintenance=period.cam_maintenance,
        )
        return NnnAllocation(
            period=period,
            status="Draft",
            tenant_monthly=sum(
                (
                    share.monthly_amount
                    for share in preview.shares
                    if share.recipient == NnnRecipient.TENANT
                ),
                ZERO,
            ),
            rhp_monthly=preview.rhp_monthly,
            monthly_total=preview.monthly_total,
            total_square_feet=preview.total_square_feet,
            unassigned_square_feet=preview.unassigned_square_feet,
            shares=preview.shares,
        )
    shares = list(period.shares.select_related("unit", "lease"))
    tenant = sum(
        (share.monthly_amount for share in shares if share.recipient == NnnRecipient.TENANT),
        ZERO,
    )
    rhp = period.rhp_monthly
    if rhp is None:
        rhp = period.monthly_total - tenant
    return NnnAllocation(
        period=period,
        status="Generated",
        tenant_monthly=tenant,
        rhp_monthly=rhp,
        monthly_total=period.monthly_total,
        total_square_feet=period.total_square_feet,
        unassigned_square_feet=period.unassigned_square_feet,
        shares=shares,
    )


@transaction.atomic
def generate_nnn(period: PropertyNnnPeriod, *, actor=None):
    """Create the unit shares and lease NNN rates for one property period."""
    period = PropertyNnnPeriod.objects.select_for_update().get(pk=period.pk)
    period.full_clean()
    if period.generated_at is not None:
        raise ValidationError("This NNN period has already been generated.")
    preview = preview_nnn(
        period.property,
        period_start=period.period_start,
        period_end=period.period_end,
        property_tax=period.property_tax,
        insurance=period.insurance,
        cam_maintenance=period.cam_maintenance,
    )
    shares_by_unit = {share.unit.pk: share for share in preview.shares}
    for share in preview.shares:
        PropertyNnnShare.objects.create(
            period=period,
            unit=share.unit,
            lease=share.lease,
            square_feet=share.square_feet,
            share_percent=share.share_percent,
            annual_amount=share.annual_amount,
            monthly_amount=share.monthly_amount,
            recipient=share.recipient,
        )
    leases = (
        Lease.objects.filter(
            unit__property=period.property,
            status__in=[LeaseStatus.ACTIVE, LeaseStatus.FUTURE],
            start_date__lte=period.period_end,
            end_date__gte=period.period_start,
        )
        .filter(models.Q(carries_nnn=True) | models.Q(template="NNN"))
        .select_related("unit")
        .order_by("start_date", "pk")
    )
    for lease in leases:
        share = shares_by_unit.get(lease.unit_id)
        if share is None:
            continue
        effective = max(period.period_start, lease.start_date)
        from apps.leases.models import NnnRate

        rate, created = NnnRate.objects.get_or_create(
            lease=lease,
            effective_from=effective,
            defaults={
                "monthly_amount": share.monthly_amount,
                "note": f"Generated from {period.property.name} NNN {period.period_start:%Y-%m}",
                "source_nnn": period,
                "set_by": actor if getattr(actor, "is_authenticated", False) else None,
            },
        )
        if not created:
            raise ValidationError(
                f"{lease.unit.label} already has an NNN rate from {effective:%b %d, %Y}."
            )
        audit_record(
            actor,
            AuditAction.NNN_RATE_SET,
            obj=rate,
            lease=lease,
            summary=f"Generated NNN {rate.monthly_amount} a month from {effective:%b %d, %Y}",
            amount=rate.monthly_amount,
            effective_from=effective,
            source_period=period.pk,
        )
    period.generated_at = timezone.now()
    period.generated_by = actor if getattr(actor, "is_authenticated", False) else None
    period.total_square_feet = preview.total_square_feet
    period.unassigned_square_feet = preview.unassigned_square_feet
    period.rhp_monthly = preview.rhp_monthly
    period.save(
        update_fields=[
            "generated_at",
            "generated_by",
            "total_square_feet",
            "unassigned_square_feet",
            "rhp_monthly",
            "updated_at",
        ]
    )
    audit_record(
        actor,
        AuditAction.NNN_PERIOD_GENERATED,
        obj=period,
        summary=f"Generated NNN for {period.property.name} {period.period_start:%Y-%m}",
        total=period.total,
        period_start=period.period_start,
        period_end=period.period_end,
    )
    return preview


@transaction.atomic
def carry_forward_nnn(period: PropertyNnnPeriod, *, actor=None) -> PropertyNnnPeriod:
    """Create the next draft from a prior worksheet without generating or billing it."""
    from datetime import date

    period = PropertyNnnPeriod.objects.select_for_update().get(pk=period.pk)
    if period.generated_at is None:
        raise ValidationError("Generate this worksheet before carrying it forward.")
    start = period.period_end + timezone.timedelta(days=1)
    end = date(start.year + 1, 11, 30)
    if PropertyNnnPeriod.objects.filter(property=period.property, period_start=start).exists():
        raise ValidationError("A worksheet already exists for the next NNN period.")
    next_period = PropertyNnnPeriod(
        property=period.property,
        period_start=start,
        period_end=end,
        property_tax=period.property_tax,
        insurance=period.insurance,
        cam_maintenance=period.cam_maintenance,
        note=f"Carried forward from {period.period_start:%Y-%m}. Review before generating.",
        carried_from=period,
        created_by=actor if getattr(actor, "is_authenticated", False) else None,
    )
    next_period.full_clean()
    next_period.save()
    audit_record(
        actor,
        AuditAction.NNN_PERIOD_GENERATED,
        obj=next_period,
        summary=f"Carried forward NNN for {period.property.name} into {start:%Y-%m}",
        period_start=start,
        period_end=end,
        carried_from=period.pk,
    )
    return next_period


def nnn_activation_blocker(lease) -> str | None:
    """Why an NNN lease cannot start billing yet, or None when it can."""
    if not lease.uses_nnn:
        return None
    if not lease.unit.square_feet:
        return f"Record square footage for {lease.unit.label} before activating this NNN lease."

    if lease.nnn_rates.exists():
        return None
    periods = PropertyNnnPeriod.objects.filter(
        property=lease.unit.property,
        generated_at__isnull=False,
        period_start__lte=lease.end_date,
        period_end__gte=lease.start_date,
        shares__unit=lease.unit,
    )
    if periods.exists():
        return None
    return (
        "NNN allocation is missing. Generate or carry forward the property worksheet, "
        "or stage an explicit NNN amount before activating this lease."
    )


@transaction.atomic
def resolve_generated_nnn(lease, *, actor=None):
    """Attach a later-activated lease to generated unit shares before billing."""
    if not lease.uses_nnn:
        return []
    from apps.leases.models import NnnRate

    periods = (
        PropertyNnnPeriod.objects.select_for_update()
        .filter(
            property=lease.unit.property,
            generated_at__isnull=False,
            period_start__lte=lease.end_date,
            period_end__gte=lease.start_date,
        )
        .order_by("period_start")
    )
    created = []
    for period in periods:
        share = period.shares.select_related("lease").filter(unit=lease.unit).first()
        if share is None:
            continue
        if share.lease_id != lease.pk and nnn_charge_blocker(period) is None:
            share.lease = lease
            share.recipient = NnnRecipient.TENANT
            share.save(update_fields=["lease", "recipient"])
        effective = max(period.period_start, lease.start_date)
        if lease.nnn_rates.filter(effective_from=effective).exists():
            continue
        rate = NnnRate(
            lease=lease,
            effective_from=effective,
            monthly_amount=share.monthly_amount,
            note=f"Resolved from {period.property.name} NNN {period.period_start:%Y-%m}",
            source_nnn=period,
            set_by=actor if getattr(actor, "is_authenticated", False) else None,
        )
        rate.full_clean()
        rate.save()
        created.append(rate)
        audit_record(
            actor,
            AuditAction.NNN_RATE_SET,
            obj=rate,
            lease=lease,
            summary=f"Resolved generated NNN {rate.monthly_amount} from {effective:%b %d, %Y}",
            amount=rate.monthly_amount,
            effective_from=effective,
            source_period=period.pk,
        )
    return created


def nnn_charge_blocker(period: PropertyNnnPeriod) -> str | None:
    """Why a generated period cannot be reset, or None when reset is safe."""
    from apps.ledger.models import Charge, ChargeKind

    if Charge.objects.filter(
        lease__nnn_rates__source_nnn=period,
        kind=ChargeKind.NNN,
        due_date__gte=period.period_start,
        due_date__lte=period.period_end,
    ).exists():
        return (
            "NNN has already been charged for this period. Correct it with a downstream "
            "adjustment instead of regenerating the worksheet."
        )
    return None


@transaction.atomic
def reset_nnn(period: PropertyNnnPeriod, *, actor=None):
    """Reopen a generated period before any NNN charge exists."""
    period = PropertyNnnPeriod.objects.select_for_update().get(pk=period.pk)
    blocker = nnn_charge_blocker(period)
    if blocker:
        raise ValidationError(blocker)
    from apps.leases.models import NnnRate

    NnnRate.objects.filter(source_nnn=period).delete()
    period.shares.all().delete()
    period.generated_at = None
    period.generated_by = None
    period.total_square_feet = None
    period.unassigned_square_feet = None
    period.rhp_monthly = None
    period.save(
        update_fields=[
            "generated_at",
            "generated_by",
            "total_square_feet",
            "unassigned_square_feet",
            "rhp_monthly",
            "updated_at",
        ]
    )
    audit_record(
        actor,
        AuditAction.NNN_PERIOD_GENERATED,
        obj=period,
        summary=f"Reopened NNN for {period.property.name} {period.period_start:%Y-%m}",
        period_start=period.period_start,
        period_end=period.period_end,
    )
