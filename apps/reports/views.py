"""Phase 10's screens: staff search, the report index, and each report with its CSV.

Every report page reads one builder from ``services``; the CSV reads the same dict, so
the download and the screen cannot disagree.
"""

import csv
import datetime as dt
from decimal import Decimal

from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.views import View

from apps.accounts.permissions import ManagerRequiredMixin, StaffRequiredMixin
from apps.reports import services

REPORT_INDEX = [
    ("rent-roll", "Rent roll", "Every unit, its occupant and what it rents for."),
    ("balances-due", "Balances due", "What each tenancy owes now, past due and coming."),
    ("payment-history", "Payment history", "Money recorded in a chosen month."),
    ("lease-expirations", "Lease expirations", "Tenancies ending in the next window."),
    ("maintenance-aging", "Maintenance aging", "Unresolved requests by how long they have waited."),
    ("property-occupancy", "Property occupancy", "Occupied and vacant units per property."),
]


FINANCIAL_REPORTS = [
    (
        "Income statement",
        "Revenue, expenses and net for a period.",
        "accounting:report-income",
    ),
    (
        "Balance sheet",
        "Assets, liabilities, equity and current earnings at a date.",
        "accounting:report-balance-sheet",
    ),
    (
        "Cash flow",
        "Bank and undeposited-funds movement by category.",
        "accounting:report-cash-flow",
    ),
    (
        "Schedule E summary",
        "Income and expense lines grouped into proposed Schedule E lines.",
        "accounting:report-schedule-e",
    ),
    (
        "AR aging",
        "Open tenant charges at a chosen date, with the AR control reconciliation.",
        "accounting:report-ar-aging",
    ),
    ("AP aging", "Unpaid vendor bills by due date.", "accounting:report-ap-aging"),
    (
        "Security deposit register",
        "What is held per tenancy and the entries behind it.",
        "accounting:report-deposits",
    ),
]


def _date(value, fallback):
    try:
        return dt.date.fromisoformat(value)
    except TypeError, ValueError:
        return fallback


def _params(request):
    today = timezone.localdate()
    return {
        "as_of": _date(request.GET.get("as_of"), today),
        "month": request.GET.get("month") or today.strftime("%Y-%m"),
        "days": request.GET.get("days") or 90,
    }


def _csv_cell(value):
    if value is None:
        return ""
    if isinstance(value, (dt.date, dt.datetime)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return f"{value:.2f}"
    return str(value)


def _csv_response(slug, report):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="{slug}.csv"'
    writer = csv.writer(response)
    writer.writerow(report["columns"])
    for row in report["rows"]:
        writer.writerow([_csv_cell(cell) for cell in row])
    if report.get("totals"):
        writer.writerow([_csv_cell(cell) for cell in report["totals"]])
    return response


class SearchView(StaffRequiredMixin, View):
    """One search across tenants, properties, units and leases."""

    template_name = "reports/search.html"

    def get(self, request):
        term = request.GET.get("q", "").strip()
        return render(request, self.template_name, {"q": term, "results": services.search(term)})


class ReportIndexView(ManagerRequiredMixin, View):
    template_name = "reports/index.html"

    def get(self, request):
        return render(
            request,
            self.template_name,
            {"reports": REPORT_INDEX, "financial_reports": FINANCIAL_REPORTS},
        )


class ReportView(ManagerRequiredMixin, View):
    template_name = "reports/report.html"

    def get(self, request, slug):
        builder = services.REPORTS.get(slug)
        if builder is None:
            raise Http404("No such report.")
        report = builder(**_params(request))
        if request.GET.get("format") == "csv":
            return _csv_response(slug, report)
        params = request.GET.copy()
        params.pop("format", None)
        report["csv_url"] = "?" + params.urlencode() + ("&" if params else "") + "format=csv"
        report["slug"] = slug
        return render(request, self.template_name, {"report": report})
