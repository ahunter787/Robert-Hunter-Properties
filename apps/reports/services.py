"""Staff search and the six Phase 10 reports (ADR-038).

Read-only, and deliberately thin: every figure a report shows comes from the same
ledger or property functions the screens use, so a report cannot disagree with them.
"""

import calendar
import datetime as dt
from decimal import Decimal

from django.db.models import Q
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.leases.models import Lease
from apps.ledger.models import Payment, PaymentKind, PaymentStatus
from apps.ledger.services import lease_search, ledger_rows
from apps.maintenance.models import MaintenanceRequest
from apps.maintenance.models import Status as WorkStatus
from apps.properties.models import Property, Unit

ZERO = Decimal("0.00")

#: A request is unresolved until somebody says it is done (or it is closed).
UNRESOLVED = (
    WorkStatus.OPEN,
    WorkStatus.ACKNOWLEDGED,
    WorkStatus.SCHEDULED,
    WorkStatus.IN_PROGRESS,
    WorkStatus.WAITING,
)
MAINTENANCE_BUCKETS = ("0–7", "8–30", "31+")


# --- search -----------------------------------------------------------------


def search(term, *, limit=8):
    """One staff search across tenants, properties, units and leases."""
    term = (term or "").strip()
    if len(term) < 2:
        return {"tenants": [], "properties": [], "units": [], "leases": []}

    tenants = (
        User.objects.filter(role=Role.TENANT)
        .filter(
            Q(first_name__icontains=term)
            | Q(last_name__icontains=term)
            | Q(username__icontains=term)
            | Q(email__icontains=term)
        )
        .order_by("last_name", "first_name", "pk")[:limit]
    )
    properties = Property.objects.filter(
        Q(name__icontains=term)
        | Q(street__icontains=term)
        | Q(city__icontains=term)
        | Q(postal_code__icontains=term)
    ).order_by("name")[:limit]
    units = (
        Unit.objects.select_related("property")
        .filter(Q(identifier__icontains=term) | Q(property__name__icontains=term))
        .order_by("property__name", "identifier")[:limit]
    )
    leases = (
        Lease.objects.filter(lease_search(term))
        .select_related("unit__property")
        .prefetch_related("lease_tenants__person")
        .distinct()
        .order_by("-start_date")[:limit]
    )
    return {
        "tenants": list(tenants),
        "properties": list(properties),
        "units": list(units),
        "leases": list(leases),
    }


# --- reports ----------------------------------------------------------------


def _tenant(lease):
    primary = lease.primary_tenant
    return primary.display_name if primary is not None else lease.tenant_names


def rent_roll(as_of=None, **_ignored):
    """Every unit at the date, with its occupant and what it rents for."""
    as_of = as_of or timezone.localdate()
    current = {
        lease.unit_id: lease
        for lease in Lease.objects.current(as_of)
        .select_related("unit__property")
        .prefetch_related("lease_tenants__person")
    }
    rows = []
    total = ZERO
    for unit in Unit.objects.select_related("property").order_by("property__name", "identifier"):
        lease = current.get(unit.pk)
        if not unit.is_active:
            status = "Out of service"
        elif lease is not None:
            status = "Occupied"
        else:
            status = "Vacant"
        rent = lease.current_base_rent if lease else ZERO
        if lease is not None:
            total += rent
        rows.append(
            [
                unit.property.name,
                unit.identifier,
                _tenant(lease) if lease else "—",
                status,
                f"{lease.start_date:%b} {lease.start_date.day}, {lease.start_date.year} – "
                f"{lease.end_date:%b} {lease.end_date.day}, {lease.end_date.year}"
                if lease
                else "—",
                rent,
                lease.deposit if lease else ZERO,
            ]
        )
    return {
        "title": "Rent roll",
        "intro": (
            f"Every unit as at {as_of:%b} {as_of.day}, {as_of.year}, who occupies it, "
            "and what it rents for."
        ),
        "columns": ["Property", "Unit", "Occupant", "Status", "Term", "Monthly rent", "Deposit"],
        "rows": rows,
        "totals": ["Total", "", "", "", "", total, ""],
        "filters": [{"name": "as_of", "label": "As of", "type": "date", "value": as_of}],
    }


def balances_due(as_of=None, **_ignored):
    """What each tenancy owes, read from the ledger the desk already uses."""
    as_of = as_of or timezone.localdate()
    rows = []
    total = ZERO
    for ledger in ledger_rows():
        total += ledger.balance_due
        rows.append(
            [
                ledger.lease.unit.property.name,
                ledger.lease.unit.identifier,
                _tenant(ledger.lease),
                ledger.due_now,
                ledger.arrears,
                ledger.not_yet_due,
                ledger.balance_due,
            ]
        )
    return {
        "title": "Balances due",
        "intro": "What each tenancy owes now, what is past due, and what is coming.",
        "columns": ["Property", "Unit", "Tenant", "Due now", "Past due", "Upcoming", "Balance"],
        "rows": rows,
        "totals": ["Total", "", "", "", "", "", total],
        "filters": [{"name": "as_of", "label": "As of", "type": "date", "value": as_of}],
    }


def payment_history(as_of=None, month=None, **_ignored):
    """Money recorded in a chosen month: receipts, expected money and reversals."""
    today = as_of or timezone.localdate()
    month = month or today.strftime("%Y-%m")
    year, key = (int(part) for part in month.split("-"))
    start = dt.date(year, key, 1)
    end = dt.date(year, key, calendar.monthrange(year, key)[1])
    rows = []
    cleared = ZERO
    pending = ZERO
    reversals = ZERO
    payments = (
        Payment.objects.filter(payment_date__range=(start, end))
        .select_related("lease__unit__property")
        .prefetch_related("lease__lease_tenants__person")
        .order_by("payment_date", "pk")
    )
    for payment in payments:
        if payment.kind == PaymentKind.REVERSAL:
            reversals += payment.amount
        elif payment.status == PaymentStatus.CLEARED:
            cleared += payment.amount
        else:
            pending += payment.amount
        rows.append(
            [
                payment.payment_date,
                payment.lease.unit.property.name,
                payment.lease.unit.identifier,
                _tenant(payment.lease),
                payment.amount,
                payment.get_kind_display(),
                payment.get_method_display(),
                payment.get_status_display(),
                payment.external_reference or "—",
            ]
        )
    return {
        "title": "Payment history",
        "columns": [
            "Date",
            "Property",
            "Unit",
            "Tenant",
            "Amount",
            "Kind",
            "Method",
            "Status",
            "Reference",
        ],
        "rows": rows,
        "intro": (
            f"Money recorded between {start:%b} {start.day} and {end:%b} {end.day}, {end.year}: "
            f"{cleared:,.2f} cleared, {pending:,.2f} expected, {reversals:,.2f} reversed."
        ),
        "totals": None,
        "filters": [{"name": "month", "label": "Month", "type": "month", "value": month}],
    }


def lease_expirations(as_of=None, days=90, **_ignored):
    """Active tenancies ending inside the window, soonest first."""
    as_of = as_of or timezone.localdate()
    rows = []
    for lease in (
        Lease.objects.expiring_within(int(days))
        .select_related("unit__property")
        .prefetch_related("lease_tenants__person")
    ):
        rows.append(
            [
                lease.unit.property.name,
                lease.unit.identifier,
                _tenant(lease),
                lease.end_date,
                (lease.end_date - as_of).days,
                lease.current_month_total,
            ]
        )
    return {
        "title": "Lease expirations",
        "intro": (
            f"Active tenancies ending within {days} days of {as_of:%b} {as_of.day}, {as_of.year}."
        ),
        "columns": ["Property", "Unit", "Tenant", "Ends", "Days left", "Monthly rent"],
        "rows": rows,
        "totals": ["Total", "", "", "", "", len(rows)],
        "filters": [
            {"name": "days", "label": "Window (days)", "type": "number", "value": days},
            {"name": "as_of", "label": "As of", "type": "date", "value": as_of},
        ],
    }


def maintenance_aging(as_of=None, **_ignored):
    """Unresolved maintenance by how long it has waited."""
    as_of = as_of or timezone.localdate()
    buckets = dict.fromkeys(MAINTENANCE_BUCKETS, ZERO)
    rows = []
    for request in (
        MaintenanceRequest.objects.filter(status__in=UNRESOLVED)
        .select_related("property", "unit")
        .order_by("created_at", "pk")
    ):
        age = (as_of - request.created_at.date()).days
        bucket = "0–7" if age <= 7 else ("8–30" if age <= 30 else "31+")
        buckets[bucket] += 1
        rows.append(
            [
                request.property.name,
                request.unit.identifier if request.unit else "—",
                request.title,
                request.get_priority_display(),
                request.get_status_display(),
                request.created_at.date(),
                age,
                bucket,
            ]
        )
    return {
        "title": "Maintenance aging",
        "intro": "Unresolved requests by how long they have been waiting.",
        "columns": [
            "Property",
            "Unit",
            "Request",
            "Priority",
            "Status",
            "Opened",
            "Age (days)",
            "Bucket",
        ],
        "rows": rows,
        "totals": ["Total", "", "", "", "", len(rows), "", ""],
        "filters": [{"name": "as_of", "label": "As of", "type": "date", "value": as_of}],
    }


def property_occupancy(as_of=None, **_ignored):
    """Units, occupied and vacant, per property — retired units included with a marker."""
    as_of = as_of or timezone.localdate()
    occupied_units = set(Lease.objects.current(as_of).values_list("unit_id", flat=True))
    rows = []
    totals = [0, 0, 0, 0, 0]
    for prop in Property.objects.prefetch_related("units").order_by("name"):
        units = list(prop.units.all())
        in_service = [unit for unit in units if unit.is_active]
        occupied = [unit for unit in in_service if unit.pk in occupied_units]
        vacant = len(in_service) - len(occupied)
        retired = len(units) - len(in_service)
        rows.append(
            [
                prop.name + ("" if prop.is_active else " (out of service)"),
                len(units),
                len(in_service),
                len(occupied),
                vacant,
                retired,
            ]
        )
        totals[0] += len(units)
        totals[1] += len(in_service)
        totals[2] += len(occupied)
        totals[3] += vacant
        totals[4] += retired
    return {
        "title": "Property occupancy",
        "intro": "Units in service, occupied and vacant, with retired units marked.",
        "columns": ["Property", "Units", "In service", "Occupied", "Vacant", "Out of service"],
        "rows": rows,
        "totals": ["Total", *totals],
        "filters": [{"name": "as_of", "label": "As of", "type": "date", "value": as_of}],
    }


REPORTS = {
    "rent-roll": rent_roll,
    "balances-due": balances_due,
    "payment-history": payment_history,
    "lease-expirations": lease_expirations,
    "maintenance-aging": maintenance_aging,
    "property-occupancy": property_occupancy,
}
