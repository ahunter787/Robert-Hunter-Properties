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


def _groups():
    """The one report library, grouped by what the reader is trying to answer."""
    from django.urls import reverse

    def link(title, description, name, **kwargs):
        return {
            "title": title,
            "description": description,
            "url": reverse(name, kwargs=kwargs or None),
        }

    return [
        {
            "title": "Financial statements",
            "description": "The period and date statements an accountant expects.",
            "links": [
                link(
                    "Income statement",
                    "Revenue, expenses and net for a period.",
                    "accounting:report-income",
                ),
                link(
                    "Balance sheet",
                    "Assets, liabilities, equity and current earnings at a date.",
                    "accounting:report-balance-sheet",
                ),
                link(
                    "Cash flow",
                    "Bank and undeposited-funds movement by category.",
                    "accounting:report-cash-flow",
                ),
            ],
        },
        {
            "title": "Receivables and payables",
            "description": "Who owes RHP, what RHP owes, and the credits in hand.",
            "links": [
                link(
                    "AR aging",
                    "Open tenant charges at a chosen date, with the tenant ledger reconciliation.",
                    "accounting:report-ar-aging",
                ),
                link(
                    "AP aging",
                    "Unpaid vendor bills by due date.",
                    "accounting:report-ap-aging",
                ),
                link(
                    "Balances due",
                    "What each tenancy owes now, past due and coming.",
                    "reports:report",
                    slug="balances-due",
                ),
                link(
                    "Security deposit register",
                    "What is held per tenancy and the entries behind it.",
                    "accounting:report-deposits",
                ),
            ],
        },
        {
            "title": "Accounting and audit",
            "description": "The books' own records, for review and audit.",
            "links": [
                link(
                    "Trial balance",
                    "Each account's ending balance on one side, as at a chosen date.",
                    "accounting:report-trial-balance",
                ),
            ],
        },
        {
            "title": "Property operations",
            "description": "Occupancy, tenancies and the money moving through them.",
            "links": [
                link(
                    "Rent roll",
                    "Every unit, its occupant and what it rents for.",
                    "reports:report",
                    slug="rent-roll",
                ),
                link(
                    "Property occupancy",
                    "Occupied and vacant units per property.",
                    "reports:report",
                    slug="property-occupancy",
                ),
                link(
                    "Lease expirations",
                    "Tenancies ending in the next window.",
                    "reports:report",
                    slug="lease-expirations",
                ),
                link(
                    "Payment history",
                    "Money recorded in a chosen month.",
                    "reports:report",
                    slug="payment-history",
                ),
            ],
        },
        {
            "title": "Maintenance",
            "description": "Work in progress and how long it has waited.",
            "links": [
                link(
                    "Maintenance aging",
                    "Unresolved requests by how long they have waited.",
                    "reports:report",
                    slug="maintenance-aging",
                ),
            ],
        },
        {
            "title": "Tax and ownership",
            "description": "Tax summaries and ownership records. Restricted while E19 is open.",
            "links": [
                link(
                    "Schedule E summary",
                    "Income and expense lines grouped into proposed Schedule E lines.",
                    "accounting:report-schedule-e",
                ),
            ],
        },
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
        groups = _groups()
        if not request.user.is_admin_or_above:
            hidden = {"Financial statements", "Accounting and audit", "Tax and ownership"}
            groups = [group for group in groups if group["title"] not in hidden]
        return render(request, self.template_name, {"groups": groups})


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
