"""B4 report screens and CSV hand-offs; every figure comes from reports.py."""

import csv
import datetime as dt
from urllib.parse import urlencode

from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.views import View

from apps.accounting import reports, services
from apps.accounts.permissions import CompanyFinanceRequiredMixin, ManagerRequiredMixin
from apps.ledger.models import ChargeKind
from apps.properties.models import Property


def _date(value, fallback):
    try:
        return dt.date.fromisoformat(value)
    except TypeError, ValueError:
        return fallback


def _period(request):
    today = timezone.localdate()
    start = _date(request.GET.get("start"), today.replace(month=1, day=1))
    end = _date(request.GET.get("end"), today)
    return start, end


def _download_url(request):
    """The CSV link for the current filters, always a download and never a page."""
    params = request.GET.copy()
    params.pop("format", None)
    params["format"] = "csv"
    return "?" + params.urlencode()


def _csv(name, header, rows):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="{name}.csv"'
    writer = csv.writer(response)
    writer.writerow(header)
    for row in rows:
        writer.writerow([str(value) if value is not None else "" for value in row])
    return response


class IncomeStatementView(CompanyFinanceRequiredMixin, View):
    template_name = "management/accounting_income_statement.html"

    def get(self, request):
        start, end = _period(request)
        report = reports.income_statement(start, end)
        if request.GET.get("format") == "csv":
            rows = [
                (start, end, "Income", row["account"].code, row["account"].name, row["amount"])
                for row in report["income"]
            ] + [
                (start, end, "Expense", row["account"].code, row["account"].name, row["amount"])
                for row in report["expenses"]
            ]
            return _csv(
                f"income-statement-{start}-{end}",
                ["start", "end", "section", "code", "account", "amount"],
                rows,
            )
        return render(
            request,
            self.template_name,
            {"report": report, "start": start, "end": end, "download_url": _download_url(request)},
        )


class BalanceSheetView(CompanyFinanceRequiredMixin, View):
    template_name = "management/accounting_balance_sheet.html"

    def get(self, request):
        as_of = _date(request.GET.get("as_of"), timezone.localdate())
        report = reports.balance_sheet(as_of)
        if request.GET.get("format") == "csv":
            rows = [
                (as_of, kind, row["code"], row["name"], row["amount"])
                for kind in ("assets", "liabilities", "equity")
                for row in report[kind]
            ]
            return _csv(
                f"balance-sheet-{as_of}",
                ["as_of", "section", "code", "account", "amount"],
                rows,
            )
        return render(
            request,
            self.template_name,
            {"report": report, "as_of": as_of, "download_url": _download_url(request)},
        )


class CashFlowView(CompanyFinanceRequiredMixin, View):
    template_name = "management/accounting_cash_flow.html"

    def get(self, request):
        start, end = _period(request)
        report = reports.cash_flow(start, end)
        if request.GET.get("format") == "csv":
            rows = [
                (start, end, row["category"], row["label"], row["amount"]) for row in report["rows"]
            ]
            return _csv(
                f"cash-flow-{start}-{end}",
                ["start", "end", "category", "label", "amount"],
                rows,
            )
        return render(
            request,
            self.template_name,
            {"report": report, "start": start, "end": end, "download_url": _download_url(request)},
        )


class ScheduleEView(CompanyFinanceRequiredMixin, View):
    template_name = "management/accounting_schedule_e.html"

    def get(self, request):
        start, end = _period(request)
        report = reports.schedule_e(start, end)
        if request.GET.get("format") == "csv":
            rows = [
                (start, end, row["line"], row["label"], row["amount"]) for row in report["lines"]
            ]
            return _csv(
                f"schedule-e-{start}-{end}",
                ["start", "end", "line", "label", "amount"],
                rows,
            )
        return render(
            request,
            self.template_name,
            {"report": report, "start": start, "end": end, "download_url": _download_url(request)},
        )


CHARGE_TYPE_CHOICES = [
    (value, label) for value, label in ChargeKind.choices if value != ChargeKind.ADJUSTMENT
]


class ARAgingView(ManagerRequiredMixin, View):
    template_name = "management/accounting_ar_aging.html"

    def _filters(self, request):
        as_of = _date(request.GET.get("as_of"), timezone.localdate())
        view = request.GET.get("view")
        if view not in ("summary", "detail"):
            view = "summary"
        property_id = request.GET.get("property") or None
        property = Property.objects.filter(pk=property_id).first() if property_id else None
        search = request.GET.get("q", "").strip()
        kind = request.GET.get("kind") or ""
        kinds = [kind] if kind in dict(CHARGE_TYPE_CHOICES) else None
        return as_of, view, property, search, kind, kinds

    def get(self, request):
        as_of, view, property, search, kind, kinds = self._filters(request)
        report = reports.ar_aging(as_of, view=view, property=property, search=search, kinds=kinds)

        if request.GET.get("format") == "csv":
            if view == "detail":
                rows = [
                    (
                        as_of,
                        row.property.name,
                        row.tenant,
                        row.unit,
                        row.charge_type,
                        row.due_date,
                        row.charge.description,
                        row.bucket,
                        row.open,
                    )
                    for row in report["rows"]
                ]
                header = [
                    "as_of",
                    "property",
                    "tenant",
                    "unit",
                    "type",
                    "due_date",
                    "description",
                    "bucket",
                    "open",
                ]
            else:
                rows = [
                    (
                        as_of,
                        group.property.name,
                        group.tenant,
                        group.unit,
                        *(group.buckets[name] for name in report["buckets"]),
                        group.unknown,
                        group.total,
                    )
                    for group in report["leases"]
                ]
                header = [
                    "as_of",
                    "property",
                    "tenant",
                    "unit",
                    *report["buckets"],
                    "unknown",
                    "total",
                ]
            return _csv(f"ar-aging-{view}-{as_of}", header, rows)

        params = request.GET.copy()
        params.pop("format", None)
        params.pop("view", None)
        context = {
            "report": report,
            "as_of": as_of,
            "view": view,
            "properties": Property.objects.active().order_by("name"),
            "property_id": property.pk if property else "",
            "charge_types": CHARGE_TYPE_CHOICES,
            "search": search,
            "kind": kind,
            "summary_url": "?" + urlencode({**params.dict(), "view": "summary"}),
            "detail_url": "?" + urlencode({**params.dict(), "view": "detail"}),
            "csv_url": "?" + urlencode({**params.dict(), "view": view, "format": "csv"}),
            "download_url": "?" + urlencode({**params.dict(), "view": view, "format": "csv"}),
        }
        return render(request, self.template_name, context)


class APAgingView(ManagerRequiredMixin, View):
    template_name = "management/accounting_ap_aging.html"

    def get(self, request):
        as_of = _date(request.GET.get("as_of"), timezone.localdate())
        report = reports.ap_aging(as_of)
        if request.GET.get("format") == "csv":
            rows = [
                (
                    as_of,
                    row["bill"].property.name,
                    row["bill"].description,
                    row["bill"].due_date,
                    row["bucket"],
                    row["amount"],
                )
                for row in report["rows"]
            ]
            return _csv(
                f"ap-aging-{as_of}",
                ["as_of", "property", "description", "due", "bucket", "amount"],
                rows,
            )
        return render(
            request,
            self.template_name,
            {"report": report, "as_of": as_of, "download_url": _download_url(request)},
        )


class DepositRegisterView(ManagerRequiredMixin, View):
    template_name = "management/accounting_deposit_register.html"

    def get(self, request):
        as_of = _date(request.GET.get("as_of"), timezone.localdate())
        report = reports.deposit_register(as_of)
        if request.GET.get("format") == "csv":
            rows = [
                (as_of, row["lease"].unit.property.name, row["lease"].unit.label, row["held"])
                for row in report["rows"]
            ]
            return _csv(
                f"deposit-register-{as_of}",
                ["as_of", "property", "unit", "held"],
                rows,
            )
        return render(
            request,
            self.template_name,
            {"report": report, "as_of": as_of, "download_url": _download_url(request)},
        )


class TrialBalanceView(CompanyFinanceRequiredMixin, View):
    """The conventional trial balance: each account's ending balance on one side."""

    template_name = "management/accounting_trial_balance.html"

    def get(self, request):
        as_of = _date(request.GET.get("as_of"), timezone.localdate())
        rows = services.trial_balance(as_of=as_of)
        activity = services.ledger_activity(as_of=as_of)
        debit_total = sum((row["debit"] for row in rows), services.ZERO)
        credit_total = sum((row["credit"] for row in rows), services.ZERO)
        if request.GET.get("format") == "csv":
            return _csv(
                f"trial-balance-{as_of}",
                ["as_of", "code", "account", "debit", "credit"],
                [
                    (as_of, row["account"].code, row["account"].name, row["debit"], row["credit"])
                    for row in rows
                ],
            )
        return render(
            request,
            self.template_name,
            {
                "as_of": as_of,
                "rows": rows,
                "activity": activity,
                "debit_total": debit_total,
                "credit_total": credit_total,
                "download_url": _download_url(request),
            },
        )
