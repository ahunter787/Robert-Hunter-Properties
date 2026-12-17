"""Read-only projections for the Tenancies directory and workspace.

These projections never create a second financial truth. They read the lease's
prefetched schedule/people and, only where the screen needs money, the existing
ledger service. The directory deliberately does not build a ledger per row.
"""

import datetime as dt
from dataclasses import dataclass
from decimal import Decimal

from django.utils import timezone

from apps.leases.models import FinancialCutover, LeaseStatus


@dataclass
class DirectoryRow:
    lease: object
    tenant_names: str
    primary_contact: object | None
    contact_name: str
    contact_email: str
    contact_phone: str
    property_name: str
    unit_name: str
    property_type: str
    status_label: str
    status_tone: str
    account_label: str
    term_progress: int
    term_label: str
    term_remaining: str
    next_event_label: str
    next_event_date: dt.date | None
    rent_amount: Decimal
    rent_label: str
    needs_setup: bool
    term_passed: bool
    archived: bool
    url: str = ""


@dataclass
class OverviewEvent:
    date: dt.date
    title: str
    amount: Decimal
    tone: str = ""
    badge: str = ""
    badge_tone: str = ""
    kind: str = ""


@dataclass
class TenancyOverview:
    """Approved individual-tenancy Overview, read without creating a second ledger."""

    current_bill: object | None
    bill_label: str
    bill_due_note: str
    bill_badge: str
    bill_badge_tone: str
    bill_total: Decimal | None
    bill_paid: Decimal
    bill_credit: Decimal
    bill_left: Decimal
    bill_paid_percent: int
    bill_left_percent: int
    nnn: Decimal
    utilities: Decimal
    has_nnn: bool
    has_utilities: bool
    rent_period_note: str
    recent_activity: list[OverviewEvent]
    due_now_differs: bool
    due_now_extra: Decimal
    opening_only: bool


def _progress(lease, today):
    if lease.status == LeaseStatus.ENDED:
        return 100
    if lease.status in (LeaseStatus.DRAFT, LeaseStatus.FUTURE):
        return 0
    if today < lease.start_date:
        return 0
    total = (lease.end_date - lease.start_date).days
    if total <= 0:
        return 100
    elapsed = (min(today, lease.end_date) - lease.start_date).days
    return max(0, min(100, round(elapsed * 100 / total)))


def _remaining(lease, today):
    if lease.status == LeaseStatus.DRAFT:
        return "Not started"
    if today < lease.start_date:
        days = (lease.start_date - today).days
        return f"Starts in {days} day{'s' if days != 1 else ''}"
    if lease.status == LeaseStatus.ENDED:
        return "Term complete"
    days = (lease.end_date - today).days
    if days < 0:
        return "Term passed"
    months = max(1, round(days / 30.44))
    return f"About {months} month{'s' if months != 1 else ''} remaining"


def _needs_setup(lease, cutover, today):
    if lease.financial_ready or lease.billing_start_date is not None:
        return False
    if lease.status != LeaseStatus.ACTIVE:
        return False
    if cutover is not None:
        return lease.start_date < cutover.first_native_date
    return lease.start_date < today.replace(day=1)


def _status(lease, today, needs_setup):
    if lease.is_archived:
        return "Archived", "muted"
    if needs_setup:
        return "Needs setup", "warn"
    if lease.status == LeaseStatus.DRAFT:
        return "Draft", "muted"
    if lease.status == LeaseStatus.FUTURE:
        return "Upcoming", "info"
    if lease.status == LeaseStatus.ENDED:
        if lease.is_settled:
            return "Ended · settled", "muted"
        return "Ended · open account", "warn"
    if today > lease.end_date:
        return "Review term", "warn"
    return "Active", "good"


def _next_event(lease, today, needs_setup):
    if needs_setup:
        return "Starting account required", None
    if lease.status == LeaseStatus.DRAFT:
        return "Activate when signed", None
    if lease.status == LeaseStatus.FUTURE:
        return "Lease starts", lease.start_date
    if lease.status == LeaseStatus.ENDED:
        if lease.is_settled:
            return "Account settled", lease.settled_at.date() if lease.settled_at else None
        return "Move-out open", lease.stopped_on
    if today > lease.end_date:
        return "Term passed — review", lease.end_date
    change = lease.next_rent_change(today=today)
    if change is not None:
        return "Rent changes", change.effective_from
    return "Term ends", lease.end_date


def _rent(lease):
    if lease.status in (LeaseStatus.DRAFT, LeaseStatus.FUTURE):
        return lease.starting_rent, "Starting monthly base rent"
    if lease.status == LeaseStatus.ENDED:
        return lease.current_base_rent, "Last monthly base rent"
    return lease.current_base_rent, "Monthly base rent"


_UNSET = object()


def directory_row(lease, *, today=None, cutover=_UNSET):
    today = today or timezone.localdate()
    if cutover is _UNSET:
        cutover = FinancialCutover.objects.first()
    contact = lease.primary_tenant or next(iter(lease.tenants), None)
    needs_setup = _needs_setup(lease, cutover, today)
    status_label, status_tone = _status(lease, today, needs_setup)
    next_label, next_date = _next_event(lease, today, needs_setup)
    rent, rent_label = _rent(lease)
    property_ = lease.unit.property
    return DirectoryRow(
        lease=lease,
        tenant_names=lease.tenant_names,
        primary_contact=contact,
        contact_name=contact.display_name if contact else "No contact recorded",
        contact_email=getattr(contact, "email", "") if contact else "",
        contact_phone=getattr(contact, "phone", "") if contact else "",
        property_name=property_.name,
        unit_name=lease.unit.identifier,
        property_type=property_.get_property_type_display(),
        status_label=status_label,
        status_tone=status_tone,
        account_label=lease.get_account_status_display(),
        term_progress=_progress(lease, today),
        term_label=f"{lease.start_date:%b %-d, %Y} – {lease.end_date:%b %-d, %Y}",
        term_remaining=_remaining(lease, today),
        next_event_label=next_label,
        next_event_date=next_date,
        rent_amount=rent,
        rent_label=rent_label,
        needs_setup=needs_setup,
        term_passed=lease.status == LeaseStatus.ACTIVE and today > lease.end_date,
        archived=lease.is_archived,
    )


def directory_rows(leases, *, today=None):
    today = today or timezone.localdate()
    cutover = FinancialCutover.objects.first()
    return [directory_row(lease, today=today, cutover=cutover) for lease in leases]


def _bill_badge(bill, ledger, lease, today):
    if bill is None:
        if lease.status == LeaseStatus.FUTURE:
            return "Upcoming", "info"
        if ledger.balance_due > 0:
            return "Balance due", "warn"
        return "Nothing due", "good"
    if bill.left <= 0:
        return "Paid in full", "good"
    if bill.credit_applied > 0:
        return "Credit applied", "info"
    if bill.paid > 0:
        return "Partly paid", "warn"
    if bill.pending >= bill.left and bill.pending > 0:
        return "Payment pending", "warn"
    if bill.date < today:
        return "Past due", "warn"
    return "Unpaid", "warn"


def _bill_due_note(bill, today):
    if bill is None:
        return ""
    day = bill.date.strftime("%B %-d, %Y")
    if bill.left <= 0:
        return f"Paid · {day}"
    if bill.date < today:
        return f"Past due · {day}"
    if bill.date == today:
        return f"Due today · {day}"
    return f"Due {day}"


def _rent_period_note(lease, today):
    if lease.status in (LeaseStatus.DRAFT, LeaseStatus.ENDED):
        return ""
    if lease.status == LeaseStatus.FUTURE:
        return f"Starts {lease.start_date.strftime('%B %-d, %Y')}"
    end = lease.end_date
    next_change = lease.next_rent_change(today=today)
    if next_change is not None:
        end = next_change.effective_from - dt.timedelta(days=1)
    if end is None:
        return ""
    return f"Through {end.strftime('%B %Y')}"


def _bill_kind_amount(bill, kind):
    if bill is None:
        return Decimal("0.00")
    return sum(
        (row.component.net for row in bill.rows if row.component.charge_kind == kind),
        Decimal("0.00"),
    )


def _recent_activity(rows, limit=5):
    events = []
    for row in rows:
        if hasattr(row, "total"):
            if getattr(row, "is_opening", False):
                continue
            amount = row.total
            tone = "received" if amount < 0 else ""
            events.append(
                OverviewEvent(
                    date=row.date,
                    title=f"{row.date.strftime('%B')} bill added to account",
                    amount=amount,
                    tone=tone,
                    kind="bill",
                )
            )
            continue
        payment = getattr(row, "payment_entry", None)
        if payment is None:
            continue
        status = payment.get_status_display()
        if payment.status == "CLEARED":
            title = "Payment received"
            tone = "received"
            badge_tone = "good"
        elif payment.status == "PENDING":
            title = "Payment pending"
            tone = ""
            badge_tone = "warn"
        else:
            title = "Payment void"
            tone = ""
            badge_tone = "muted"
        events.append(
            OverviewEvent(
                date=row.date,
                title=title,
                amount=payment.amount,
                tone=tone,
                badge=status,
                badge_tone=badge_tone,
                kind="payment",
            )
        )
        if len(events) >= 20:
            break
    events.sort(key=lambda event: (event.date, event.kind == "payment"), reverse=True)
    return events[:limit]


def tenancy_overview(lease, ledger, transaction_rows, *, today=None):
    """Combine the approved Overview's bill, period and recent activity.

    ``transaction_rows`` is the already-authorized all-history projection.  This
    function only selects and labels it; it never changes allocation or totals.
    """
    today = today or timezone.localdate()
    current_bill = next(
        (
            row
            for row in transaction_rows
            if hasattr(row, "total") and not getattr(row, "is_opening", False)
        ),
        None,
    )
    bill_total = current_bill.total if current_bill is not None else None
    bill_paid = current_bill.paid if current_bill is not None else Decimal("0.00")
    bill_credit = current_bill.credit_applied if current_bill is not None else Decimal("0.00")
    bill_left = current_bill.left if current_bill is not None else Decimal("0.00")
    applied = bill_paid + bill_credit
    denominator = applied + bill_left
    paid_percent = round(applied * 100 / denominator) if denominator > 0 else 0
    nnn = _bill_kind_amount(current_bill, "NNN") if current_bill else lease.current_nnn
    utilities = (
        _bill_kind_amount(current_bill, "RESPONSIBILITY") if current_bill else Decimal("0.00")
    )
    has_nnn = bool(lease.uses_nnn or nnn)
    has_utilities = bool(
        current_bill
        and any(row.component.charge_kind == "RESPONSIBILITY" for row in current_bill.rows)
    )
    badge, badge_tone = _bill_badge(current_bill, ledger, lease, today)
    due_now_differs = bool(current_bill and ledger.due_now != current_bill.left)
    due_now_extra = (ledger.due_now - current_bill.left) if current_bill else Decimal("0.00")
    return TenancyOverview(
        current_bill=current_bill,
        bill_label=f"{current_bill.date.strftime('%B')} bill" if current_bill else "",
        bill_due_note=_bill_due_note(current_bill, today),
        bill_badge=badge,
        bill_badge_tone=badge_tone,
        bill_total=bill_total,
        bill_paid=bill_paid,
        bill_credit=bill_credit,
        bill_left=bill_left,
        bill_paid_percent=paid_percent,
        bill_left_percent=100 - paid_percent if denominator > 0 else 0,
        nnn=nnn,
        utilities=utilities,
        has_nnn=has_nnn,
        has_utilities=has_utilities,
        rent_period_note=_rent_period_note(lease, today),
        recent_activity=_recent_activity(transaction_rows),
        due_now_differs=due_now_differs,
        due_now_extra=due_now_extra,
        opening_only=current_bill is None
        and any(getattr(row, "is_opening", False) for row in transaction_rows),
    )
