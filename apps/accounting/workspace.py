"""Section data for the accounting workspace (E20 amendments, ADR-039).

Six primary sections — Overview, Transactions, Vendor bills, Banking, Bookkeeping, Tools —
and four Tools pages. One URL, one shell; each builder returns what its partial needs.
"""

from django.core.paginator import Paginator
from django.db.models import Q, Sum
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

TABS = (
    ("income-expenses", "Income & Expenses"),
    ("journals", "Journals"),
    ("chart", "Chart of Accounts"),
    ("close", "Close"),
)
TOOLS = (
    ("tools", "Tools"),
    ("opening", "Opening balances"),
    ("exports", "Accountant exports"),
    ("owner-equity", "Owner equity"),
)
SECTIONS = TABS + TOOLS
SECTION_KEYS = {key for key, _label in SECTIONS}
SECTION_LABELS = dict(SECTIONS)
TAB_FOR_SECTION = {key: key for key, _label in TABS}
TAB_FOR_SECTION.update({key: "tools" for key, _label in TOOLS})
#: Old section URLs keep working; the view redirects them to their new tab.
ALIASES = {
    "overview": "income-expenses",
    "transactions": "journals",
    "journal": "journals",
    "vendor-bills": "income-expenses",
    "bookkeeping": "close",
    "book-checks": "close",
    "period-close": "close",
    "accounts": "chart",
    "chart-account": "chart",
    "starting-balances": "opening",
    "accountant-exports": "exports",
    "owner-money": "owner-equity",
}
TOOL_SECTION_KEYS = {key for key, _label in TOOLS}
PAGE_SIZE = 50


def section_context(section, request):
    """The context for one section, or ``None`` if it has no builder here."""
    builders = {
        "income-expenses": _income_expenses,
        "banking": _banking,
        "journals": _journals,
        "chart": _chart,
        "close": _close,
        "tools": _tools,
        "opening": _opening,
        "exports": _exports,
        "owner-equity": _owner_equity,
    }
    builder = builders.get(section)
    return builder(request) if builder else None


def _transactions(request):
    query = request.GET.get("q", "").strip()
    entries = (
        JournalEntry.objects.select_related("lease__unit__property", "property")
        .prefetch_related("lines__account", "lease__lease_tenants__person")
        .annotate(amount=Sum("lines__debit"))
    )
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
    return {"page_obj": page, "search": query}


def _vendor_bills(request):
    bills = (
        VendorBill.objects.select_related("property", "vendor", "expense_account")
        .prefetch_related("payments")
        .order_by("due_date", "pk")
    )
    return {
        "page_obj": Paginator(bills, PAGE_SIZE).get_page(request.GET.get("page")),
        "payables": services.payables_snapshot(),
    }


def _banking(_request):
    return {
        "accounts": BankAccount.objects.select_related("chart_account").filter(is_active=True),
        "banks": services.bank_snapshot(),
    }


def _income_expenses(request):
    context = _vendor_bills(request)
    show_journals = request.user.is_admin_or_above
    context["show_journals"] = show_journals
    if show_journals:
        context["recent_entries"] = (
            JournalEntry.objects.select_related("lease__unit__property", "property")
            .annotate(amount=Sum("lines__debit"))
            .order_by("-posted_on", "-pk")[:12]
        )
    return context


def _journals(request):
    return _transactions(request)


def _close(request):
    return _bookkeeping(request)


def _bookkeeping(request):
    from apps.accounting.forms import ClosingForm

    tie = services.receivables_snapshot()
    rows = services.trial_balance()
    return {
        "tie": tie,
        "trial_debit": sum((row["debit"] for row in rows), services.ZERO),
        "trial_credit": sum((row["credit"] for row in rows), services.ZERO),
        "pending": services.pending_summary(),
        "banks": services.bank_snapshot(),
        "close_form": ClosingForm(initial={"as_of": timezone.localdate()}),
        "latest_close": services.latest_close_date(),
    }


def _tools(request):
    return {"tools": TOOLS}


def _chart(_request):
    return {
        "accounts": ChartAccount.objects.prefetch_related("mappings").order_by("code"),
    }


def _opening(_request):
    return {
        "batches": OpeningBalanceBatch.objects.select_related(
            "journal", "created_by"
        ).prefetch_related("lines__account"),
    }


def _exports(_request):
    return {
        "today": timezone.localdate(),
        "batches": ExportBatch.objects.select_related("created_by")[:50],
    }


def _owner_equity(_request):
    from apps.accounting.forms import OwnerTransactionForm

    return {
        "form": OwnerTransactionForm(initial={"date": timezone.localdate()}),
        "transactions": OwnerTransaction.objects.select_related("bank_account", "journal").order_by(
            "-date", "-pk"
        ),
    }
