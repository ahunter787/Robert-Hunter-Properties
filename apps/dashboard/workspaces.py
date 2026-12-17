"""Two staff landing views built from the existing records (December 2026 UX)."""

import datetime as dt
from collections import defaultdict
from decimal import Decimal

from django.urls import reverse
from django.utils import timezone

from apps.accounting import services as accounting_services
from apps.accounting.models import ChartAccount
from apps.dashboard import services
from apps.leases.models import Lease, LeaseStatus
from apps.ledger import services as ledger_services
from apps.properties.models import Property, PropertyNnnPeriod

ZERO = Decimal("0.00")


def book_balance(code):
    if not ChartAccount.objects.filter(code=code).exists():
        return ZERO
    try:
        return accounting_services.account_balance(code)
    except Exception:  # an unseeded chart must not break the landing page
        return ZERO


def _unresolved_move_outs():
    return Lease.objects.filter(status=LeaseStatus.ENDED, account_status="OPEN").select_related(
        "unit__property"
    )


def _portfolio_rows():
    occupied = set(Lease.objects.current().values_list("unit_id", flat=True))
    past_due = defaultdict(lambda: ZERO)
    for row in ledger_services.ledger_rows():
        past_due[row.lease.unit.property_id] += row.arrears
    rows = []
    for prop in Property.objects.active().prefetch_related("units").order_by("name"):
        units = [unit for unit in prop.units.all() if unit.is_active]
        occupied_count = sum(1 for unit in units if unit.pk in occupied)
        rows.append(
            {
                "property": prop,
                "units": len(units),
                "occupied": occupied_count,
                "occupancy": round(occupied_count * 100 / len(units)) if units else 0,
                "past_due": past_due[prop.pk],
            }
        )
    return rows


def _owner_attention(projection):
    metrics = projection["metrics"]
    decision, awareness, routine = [], [], []

    for row in metrics["ending-30"].rows:
        decision.append(
            {
                "label": "Lease renewal approaching",
                "detail": f"{row.label} · {row.context}",
                "url": row.url,
                "badge": "Decision needed",
                "tone": "warn",
            }
        )
    for item in projection["attention"]:
        if "insurance" in item["label"].lower():
            decision.append(
                {
                    "label": item["label"],
                    "detail": item["detail"],
                    "url": item["url"],
                    "badge": "Decision needed",
                    "tone": "warn",
                }
            )

    for row in metrics["urgent"].rows:
        awareness.append(
            {
                "label": row.label,
                "detail": f"{row.context} · {row.status}" if row.status else row.context,
                "url": row.url,
                "badge": "Monitoring",
                "tone": "info",
            }
        )
    today = timezone.localdate()
    for period in PropertyNnnPeriod.objects.filter(
        generated_at__isnull=False, period_end__lt=today
    ).select_related("property"):
        if PropertyNnnPeriod.objects.filter(
            property=period.property, period_start=period.period_end + dt.timedelta(days=1)
        ).exists():
            continue
        awareness.append(
            {
                "label": f"NNN period missing · {period.property.name}",
                "detail": f"The generated period ended {period.period_end:%b %d, %Y}.",
                "url": reverse("portfolio:nnn-detail", args=[period.pk]),
                "badge": "Decision needed",
                "tone": "warn",
            }
        )

    for lease in _unresolved_move_outs():
        awareness.append(
            {
                "label": f"Move-out · {lease.unit.label}",
                "detail": "Occupancy ended; financial account still open.",
                "url": reverse("leases:lease-move-out", args=[lease.pk]),
                "badge": "Monitor",
                "tone": "warn",
            }
        )
    for row in metrics["needs-reply"].rows:
        awareness.append(
            {
                "label": "Conversation waiting for RHP",
                "detail": f"{row.label} · {row.context}",
                "url": row.url,
                "badge": "Needs reply",
                "tone": "info",
            }
        )

    routine_count = (
        max(metrics["maintenance"].value - len(metrics["urgent"].rows), 0)
        + metrics["unread"].value
        + Lease.objects.filter(status=LeaseStatus.DRAFT).count()
    )
    if routine_count:
        routine.append(
            {
                "label": "Routine operations",
                "detail": (
                    f"{routine_count} routine item"
                    f"{'s' if routine_count != 1 else ''} are in Operations."
                ),
                "url": reverse("manage:home") + "?workspace=operations",
            }
        )
    return decision, awareness, routine


def business_overview(user):
    projection = services.project(user)
    metrics = projection["metrics"]
    in_service = metrics["units"].value
    occupied = metrics["occupied"].value
    decision, awareness, routine = _owner_attention(projection)
    return {
        "as_of": timezone.localdate(),
        "attention": decision + awareness,
        "decision_count": len(decision),
        "attention_count": len(decision) + len(awareness),
        "portfolio": _portfolio_rows(),
        "metrics": [
            {
                "label": "Payments received",
                "value": metrics["month-payments"].value,
                "money": True,
                "help": "Cleared receipts recorded this month.",
                "tone": "good",
            },
            {
                "label": "Past-due charges",
                "value": metrics["past-due"].value,
                "money": True,
                "help": f"{metrics['overdue-accounts'].value} account"
                f"{'s' if metrics['overdue-accounts'].value != 1 else ''} overdue.",
                "tone": "danger",
            },
            {
                "label": "Occupancy",
                "value": f"{round(occupied * 100 / in_service) if in_service else 0}%",
                "help": f"{occupied} of {in_service} in-service units occupied.",
            },
            {
                "label": "Operating cash",
                "value": book_balance("1110"),
                "money": True,
                "help": "Operating bank book balance — not a spendable-cash claim.",
            },
        ],
        "operating_cash": book_balance("1110"),
        "deposits_held": book_balance("2300"),
        "routine": routine,
    }


def _queue(projection):
    metrics = projection["metrics"]
    rows = []
    for row in metrics["urgent"].rows:
        rows.append(
            {
                "icon": "⚒",
                "title": row.label,
                "context": f"{row.context} · {row.status}",
                "url": row.url,
                "badge": "Urgent",
                "tone": "danger",
                "rank": 0,
            }
        )
    for row in metrics["overdue-accounts"].rows:
        rows.append(
            {
                "icon": "$",
                "title": "Review overdue rent",
                "context": f"{row.label} · {row.context}",
                "url": row.url,
                "badge": "Past due",
                "tone": "warn",
                "rank": 1,
            }
        )
    for lease in _unresolved_move_outs():
        rows.append(
            {
                "icon": "▤",
                "title": f"Continue move-out · {lease.unit.label}",
                "context": "Ended tenancy · financial account open",
                "url": reverse("leases:lease-move-out", args=[lease.pk]),
                "badge": "Move-out",
                "tone": "warn",
                "rank": 2,
            }
        )
    for row in metrics["ending-30"].rows:
        rows.append(
            {
                "icon": "▤",
                "title": "Prepare lease renewal",
                "context": f"{row.label} · {row.context}",
                "url": row.url,
                "badge": "Upcoming",
                "tone": "info",
                "rank": 3,
            }
        )
    for row in metrics["needs-reply"].rows:
        rows.append(
            {
                "icon": "✉",
                "title": "Reply to the tenant",
                "context": f"{row.label} · {row.context}",
                "url": row.url,
                "badge": "Needs reply",
                "tone": "info",
                "rank": 4,
            }
        )
    return sorted(rows, key=lambda item: item["rank"])[:10]


def operations_today(user):
    projection = services.project(user)
    metrics = projection["metrics"]
    today = timezone.localdate()
    new_maintenance = sum(
        1
        for row in metrics["maintenance"].rows
        if row.date is not None and row.date.date() >= today - timezone.timedelta(days=7)
    )
    return {
        "as_of": today,
        "metrics": [
            {
                "label": "Past-due accounts",
                "value": metrics["overdue-accounts"].value,
                "help": "Tenancies with a past-due amount.",
                "tone": "danger" if metrics["overdue-accounts"].value else "",
            },
            {
                "label": "New maintenance requests",
                "value": new_maintenance,
                "help": "Unresolved requests opened in the last seven days.",
            },
            {
                "label": "Upcoming renewals",
                "value": metrics["ending-30"].value,
                "help": "Leases ending within 30 days.",
            },
            {
                "label": "Unread messages",
                "value": metrics["unread"].value,
                "help": "Conversations you have not read.",
            },
        ],
        "queue": _queue(projection),
        "projection": projection,
    }
