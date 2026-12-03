"""AR ageing as of a date, reconstructed from the ledger's own facts.

The report used to filter charges by due date and then use today's allocations, so a
past-dated report understated what was owed. This module reads the same rows, but only
those effective at the as-of date, and keeps the journal's own dating rules:

============================  ==============================  ==========================
Fact                          Effective date used             Because
============================  ==============================  ==========================
Charge                        ``due_date``                    ``post_charge`` posts there
Adjustment                    the corrected charge's due date  ``create_adjustment`` copies it
Receipt                       ``payment_date``                 ``post_payment`` posts there
Reversal                      the reversal's payment date      same rule
Allocation / release          ``FundsApplication.created_at``  ``post_application`` posts there
Opening credit                its due date, plus applications  credits live in 2400, never AR
Withheld-deposit application  the allocation's date            Dr 2300 / Cr 1200
Repayment plan                the installment's due date       confirmed repayment dates
============================  ==============================  ==========================

Corrections are dated to the original charge, exactly as the journal records them, so a
report for a past date reflects corrections known today. That is deliberate: the report
must reconcile with the books. Stricter point-in-time correction dating is a separate
decision (ADR-037).
"""

import datetime as dt
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal

from django.db.models import Prefetch
from django.utils import timezone

from apps.leases.models import Lease, LeaseStatus, LeaseTenant
from apps.ledger.models import (
    Charge,
    ChargeKind,
    Direction,
    PaymentKind,
    PaymentStatus,
    RepaymentPlan,
)

ZERO = Decimal("0.00")

#: The aged buckets, oldest boundary first. ``unknown`` is separate, never a bucket:
#: a brought-forward balance has no verified age and is not aged into one.
BUCKETS = ("current", "1–30", "31–60", "61–90", "91+")
UNKNOWN = "unknown"


@dataclass
class AgingRow:
    """One open charge (or one plan installment) as it stood at the as-of date."""

    lease: object
    charge: object
    due_date: dt.date
    open: Decimal
    bucket: str
    unknown: bool = False
    #: Computed once, so templates and CSV read a field rather than repeat the traversal.
    property: object = field(init=False)
    unit: str = field(init=False)
    tenant: str = field(init=False)
    charge_type: str = field(init=False)

    def __post_init__(self):
        self.property = self.lease.unit.property
        self.unit = self.lease.unit.label
        self.tenant = tenant_name(self.lease)
        self.charge_type = self.charge.get_kind_display()


@dataclass
class LeaseAging:
    """One lease's open charges, with what the summary and reconciliation need."""

    lease: object
    rows: list = field(default_factory=list)
    buckets: dict = field(default_factory=dict)
    unknown: Decimal = ZERO
    total: Decimal = ZERO
    unapplied: Decimal = ZERO
    credits_unapplied: Decimal = ZERO
    not_yet_due: Decimal = ZERO
    scheduled: Decimal = ZERO
    property: object = field(init=False)
    unit: str = field(init=False)
    tenant: str = field(init=False)

    def __post_init__(self):
        self.property = self.lease.unit.property
        self.unit = self.lease.unit.label
        self.tenant = tenant_name(self.lease)


def tenant_name(lease) -> str:
    """The primary tenant's name, or every name when nobody is marked primary."""
    primary = lease.primary_tenant
    if primary is not None:
        return primary.display_name
    return lease.tenant_names


def bucket_for(due_date: dt.date, as_of: dt.date, *, unknown: bool = False) -> str:
    """The ageing bucket for an obligation due on ``due_date``."""
    if unknown:
        return UNKNOWN
    age = (as_of - due_date).days
    if age <= 0:
        return "current"
    if age <= 30:
        return "1–30"
    if age <= 60:
        return "31–60"
    if age <= 90:
        return "61–90"
    return "91+"


def _release_map(applications):
    releases = defaultdict(list)
    for row in applications:
        if row.reverses_id:
            releases[row.reverses_id].append(row)
    return releases


def _effective_applications(applications, as_of):
    """Allocations in force at ``as_of``: created by then, not released by then."""
    releases = _release_map(applications)
    effective = []
    for row in applications:
        if row.reverses_id:
            # A release row is not an allocation; it cancels its original.
            continue
        if row.created_at.date() > as_of:
            continue
        if any(release.created_at.date() <= as_of for release in releases.get(row.pk, ())):
            continue
        effective.append(row)
    return effective


def _plan_as_of(lease, charge_id, as_of):
    """The repayment-plan version in force for a charge at ``as_of``, if any."""
    plans = [
        plan
        for plan in lease.repayment_plans.all()
        if plan.charge_id == charge_id and plan.created_at.date() <= as_of
    ]
    if not plans:
        return None
    return max(plans, key=lambda plan: (plan.created_at, plan.pk))


def _lease_aging(lease, as_of, kinds):
    group = LeaseAging(lease=lease)
    group.buckets = dict.fromkeys(BUCKETS, ZERO)

    charges = list(lease.charges.all())
    adjustments = defaultdict(Decimal)
    for charge in charges:
        if charge.kind == ChargeKind.ADJUSTMENT and charge.adjusts_id:
            adjustments[charge.adjusts_id] += charge.balance_effect

    applications = _effective_applications(list(lease.funds_applications.all()), as_of)
    applied_by_target = defaultdict(Decimal)
    applied_by_installment = defaultdict(Decimal)
    applied_from_payment = defaultdict(Decimal)
    applied_from_credit = defaultdict(Decimal)
    for row in applications:
        applied_by_target[row.target_id] += row.amount
        if row.installment_key:
            applied_by_installment[(row.target_id, row.installment_key)] += row.amount
        if row.source_payment_id:
            applied_from_payment[row.source_payment_id] += row.amount
        if row.source_charge_id:
            applied_from_credit[row.source_charge_id] += row.amount

    for charge in charges:
        if charge.kind == ChargeKind.ADJUSTMENT:
            continue
        if kinds and charge.kind not in kinds:
            continue
        net = charge.balance_effect + adjustments.get(charge.pk, ZERO)

        if charge.kind == ChargeKind.OPENING and charge.direction == Direction.DECREASE:
            # A brought-forward credit is money owed to the tenant, classified in 2400.
            if charge.due_date <= as_of:
                remaining = -net - applied_from_credit.get(charge.pk, ZERO)
                if remaining > ZERO:
                    group.credits_unapplied += remaining
            continue
        if net <= ZERO:
            continue

        plan = _plan_as_of(lease, charge.pk, as_of)
        if plan is not None:
            for installment in plan.installments.all():
                applied = applied_by_installment.get((charge.pk, installment.key), ZERO)
                left = installment.amount - applied
                if left <= ZERO:
                    continue
                if installment.due_date > as_of:
                    # The charge is already posted in full; only its schedule is ahead.
                    group.scheduled += left
                    continue
                group.rows.append(
                    AgingRow(
                        lease=lease,
                        charge=charge,
                        due_date=installment.due_date,
                        open=left,
                        bucket=bucket_for(installment.due_date, as_of),
                    )
                )
            continue

        left = net - applied_by_target.get(charge.pk, ZERO)
        if left <= ZERO:
            continue
        if charge.due_date > as_of:
            group.not_yet_due += left
            continue
        group.rows.append(
            AgingRow(
                lease=lease,
                charge=charge,
                due_date=charge.due_date,
                open=left,
                bucket=bucket_for(charge.due_date, as_of, unknown=charge.aging_unknown),
                unknown=charge.aging_unknown,
            )
        )

    reversed_receipts = {
        payment.reverses_id
        for payment in lease.payments.all()
        if payment.kind == PaymentKind.REVERSAL
        and payment.reverses_id
        and payment.payment_date <= as_of
    }
    for payment in lease.payments.all():
        if payment.reverses_id:
            continue
        if payment.kind != PaymentKind.RECEIVED or payment.status != PaymentStatus.CLEARED:
            continue
        if payment.payment_date > as_of or payment.pk in reversed_receipts:
            continue
        group.unapplied += payment.amount - applied_from_payment.get(payment.pk, ZERO)

    for row in group.rows:
        if row.unknown:
            group.unknown += row.open
        else:
            group.buckets[row.bucket] += row.open
        group.total += row.open
    return group


def open_items(as_of=None, *, property=None, search="", kinds=None):
    """Open charges and their lease grouping, reconstructed at ``as_of``.

    ``property`` filters by property, ``search`` reuses the desk's lease search, and
    ``kinds`` restricts the charge types shown (adjustments are always folded into the
    charge they correct, never shown as a row).
    """
    as_of = as_of or timezone.localdate()
    from apps.ledger.services import lease_search

    leases = (
        Lease.objects.exclude(status=LeaseStatus.DRAFT)
        .select_related("unit__property")
        .prefetch_related(
            Prefetch("charges", queryset=Charge.objects.select_related("responsibility")),
            Prefetch("lease_tenants", queryset=LeaseTenant.objects.select_related("person")),
            "payments",
            "funds_applications",
            Prefetch(
                "repayment_plans", queryset=RepaymentPlan.objects.prefetch_related("installments")
            ),
        )
        .order_by("unit__property__name", "unit__identifier", "pk")
    )
    if property is not None:
        leases = leases.filter(unit__property=property)
    if search:
        leases = leases.filter(lease_search(search)).distinct()

    groups = []
    rows = []
    for lease in leases:
        group = _lease_aging(lease, as_of, kinds)
        if (
            not group.rows
            and group.unapplied == ZERO
            and group.credits_unapplied == ZERO
            and group.not_yet_due == ZERO
            and group.scheduled == ZERO
        ):
            continue
        groups.append(group)
        rows.extend(group.rows)

    rows.sort(
        key=lambda row: (row.lease.unit.property.name, row.lease.unit.identifier, row.due_date)
    )
    buckets = dict.fromkeys(BUCKETS, ZERO)
    for group in groups:
        for name, amount in group.buckets.items():
            buckets[name] += amount
    return {
        "as_of": as_of,
        "leases": groups,
        "rows": rows,
        "buckets": buckets,
        "unknown": sum((group.unknown for group in groups), ZERO),
        "total": sum((group.total for group in groups), ZERO),
        "unapplied": sum((group.unapplied for group in groups), ZERO),
        "credits_unapplied": sum((group.credits_unapplied for group in groups), ZERO),
        "not_yet_due": sum((group.not_yet_due for group in groups), ZERO),
        "scheduled": sum((group.scheduled for group in groups), ZERO),
    }
