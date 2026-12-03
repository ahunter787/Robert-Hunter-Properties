"""Section data for the accounting workspace (ADR-039).

One URL, one shell, ten sections. Each builder returns only what its partial needs; the
existing form and drill-down views keep their own URLs.
"""

from django.core.paginator import Paginator
from django.db.models import Q
from django.utils import timezone

from apps.accounting import services
from apps.accounting.models import (
    BankAccount,
    ChartAccount,
    ExportBatch,
    JournalEntry,
    OpeningBalanceBatch,
    OwnerTransaction,
    VendorBill,
)

SECTIONS = (
    ("overview", "Overview"),
    ("journal", "Journal"),
    ("accounts", "Accounts"),
    ("book-checks", "Book checks"),
    ("starting-balances", "Starting balances"),
    ("vendor-bills", "Vendor bills"),
    ("banking", "Banking"),
    ("accountant-exports", "Accountant exports"),
    ("owner-money", "Owner money"),
    ("period-close", "Period close"),
)
SECTION_KEYS = {key for key, _label in SECTIONS}
SECTION_LABELS = dict(SECTIONS)

PAGE_SIZE = 50


def section_context(section, request):
    """The context for one section, or ``None`` if it has no builder here."""
    builders = {
        "overview": _overview,
        "journal": _journal,
        "accounts": _accounts,
        "book-checks": _book_checks,
        "starting-balances": _starting_balances,
        "vendor-bills": _vendor_bills,
        "banking": _banking,
        "accountant-exports": _accountant_exports,
        "owner-money": _owner_money,
        "period-close": _period_close,
    }
    builder = builders.get(section)
    return builder(request) if builder else None


def _overview(_request):
    rows = services.trial_balance()
    return {
        "rows": rows,
        "debit_total": sum((row["debit"] for row in rows), services.ZERO),
        "credit_total": sum((row["credit"] for row in rows), services.ZERO),
        "tb_difference": sum((row["debit"] for row in rows), services.ZERO)
        - sum((row["credit"] for row in rows), services.ZERO),
        "tie": services.ar_control_tie(),
        "pending": services.pending_counts(),
        "journal_count": JournalEntry.objects.count(),
        "account_count": ChartAccount.objects.filter(is_active=True).count(),
    }


def _journal(request):
    query = request.GET.get("q", "").strip()
    entries = JournalEntry.objects.select_related(
        "lease__unit__property", "property"
    ).prefetch_related("lines__account")
    if query:
        entries = entries.filter(
            Q(source_key__icontains=query)
            | Q(event_type__icontains=query)
            | Q(memo__icontains=query)
            | Q(property__name__icontains=query)
            | Q(lease__unit__identifier__icontains=query)
            | Q(lease__unit__property__name__icontains=query)
        )
    page = Paginator(entries.order_by("-posted_on", "-pk"), PAGE_SIZE).get_page(
        request.GET.get("page")
    )
    return {"page_obj": page, "search": query, "paginator": page.paginator}


def _accounts(_request):
    return {
        "accounts": ChartAccount.objects.prefetch_related("mappings").order_by("code"),
    }


def _book_checks(_request):
    rows = services.trial_balance()
    return {
        "rows": rows,
        "debit_total": sum((row["debit"] for row in rows), services.ZERO),
        "credit_total": sum((row["credit"] for row in rows), services.ZERO),
        "tb_difference": sum((row["debit"] for row in rows), services.ZERO)
        - sum((row["credit"] for row in rows), services.ZERO),
        "tie": services.ar_control_tie(),
        "pending": services.pending_counts(),
    }


def _starting_balances(_request):
    return {
        "batches": OpeningBalanceBatch.objects.select_related(
            "journal", "created_by"
        ).prefetch_related("lines__account"),
    }


def _vendor_bills(request):
    bills = (
        VendorBill.objects.select_related("property", "vendor", "expense_account")
        .prefetch_related("payments")
        .order_by("due_date", "pk")
    )
    return {"page_obj": Paginator(bills, PAGE_SIZE).get_page(request.GET.get("page"))}


def _banking(_request):
    return {"accounts": BankAccount.objects.select_related("chart_account").filter(is_active=True)}


def _accountant_exports(_request):
    return {
        "today": timezone.localdate(),
        "batches": ExportBatch.objects.select_related("created_by")[:50],
    }


def _owner_money(_request):
    from apps.accounting.forms import OwnerTransactionForm

    return {
        "form": OwnerTransactionForm(initial={"date": timezone.localdate()}),
        "transactions": OwnerTransaction.objects.select_related("bank_account", "journal").order_by(
            "-date", "-pk"
        ),
    }


def _period_close(_request):
    from apps.accounting.forms import ClosingForm

    return {"form": ClosingForm(initial={"as_of": timezone.localdate()})}
