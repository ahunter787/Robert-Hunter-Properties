"""Manager-only B1 accounting surfaces: controls, journals and the chart.

There is deliberately no tenant-facing journal screen. The GL is an office view over the
same tenancy facts; a tenant sees their statement, not the books.
"""

from django.core.exceptions import ValidationError
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views import View
from django.views.generic import DetailView

from apps.accounting import services, workspace
from apps.accounting.models import ChartAccount, JournalEntry, JournalLine
from apps.accounts.permissions import ADMIN_ROLES, CompanyFinanceRequiredMixin, ManagerRequiredMixin


class JournalDetailView(CompanyFinanceRequiredMixin, DetailView):
    template_name = "management/accounting_journal_detail.html"
    context_object_name = "entry"

    def get_queryset(self):
        return JournalEntry.objects.select_related(
            "lease__unit__property", "property", "created_by"
        ).prefetch_related("lines__account")


class OpeningBalanceCreateView(CompanyFinanceRequiredMixin, View):
    template_name = "management/accounting_opening_form.html"

    def get(self, request):
        from django.utils import timezone

        from apps.accounting.forms import OpeningBalanceForm, OpeningLineFormSet

        return render(
            request,
            self.template_name,
            {
                "form": OpeningBalanceForm(initial={"as_of": timezone.localdate()}),
                "formset": OpeningLineFormSet(),
            },
        )

    def post(self, request):
        from django.contrib import messages

        from apps.accounting.forms import OpeningBalanceForm, OpeningLineFormSet

        form = OpeningBalanceForm(request.POST)
        formset = OpeningLineFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            lines = []
            for row in formset.cleaned_data:
                if not row or not row.get("account"):
                    continue
                lines.append(
                    {
                        "account": row["account"],
                        "property": row.get("property"),
                        "debit": row.get("debit") or 0,
                        "credit": row.get("credit") or 0,
                        "memo": row.get("memo", ""),
                    }
                )
            try:
                services.post_opening_batch(
                    as_of=form.cleaned_data["as_of"],
                    note=form.cleaned_data["note"],
                    lines=lines,
                    actor=request.user,
                )
            except ValidationError as exc:
                form.add_error(None, exc.messages[0])
            else:
                messages.success(request, "Opening balances posted.")
                return redirect(f"{reverse('accounting:overview')}?section=starting-balances")
        return render(
            request,
            self.template_name,
            {"form": form, "formset": formset},
        )


class VendorBillCreateView(ManagerRequiredMixin, View):
    template_name = "management/accounting_bill_form.html"

    def get(self, request):
        from apps.accounting.forms import VendorBillForm

        return render(request, self.template_name, {"form": VendorBillForm()})

    def post(self, request):
        from django.contrib import messages

        from apps.accounting.forms import VendorBillForm

        form = VendorBillForm(request.POST)
        if form.is_valid():
            try:
                bill = services.record_vendor_bill(
                    property=form.cleaned_data["property"],
                    vendor=form.cleaned_data.get("vendor"),
                    expense_account=form.cleaned_data["expense_account"],
                    description=form.cleaned_data["description"],
                    amount=form.cleaned_data["amount"],
                    received_on=form.cleaned_data["received_on"],
                    due_date=form.cleaned_data["due_date"],
                    note=form.cleaned_data.get("note", ""),
                    actor=request.user,
                )
            except ValidationError as exc:
                form.add_error(None, exc.messages[0])
            else:
                messages.success(request, "Vendor bill recorded.")
                return redirect("accounting:bill-detail", pk=bill.pk)
        return render(request, self.template_name, {"form": form})


class VendorBillDetailView(ManagerRequiredMixin, View):
    template_name = "management/accounting_bill_detail.html"

    def _bill(self, pk):
        from django.shortcuts import get_object_or_404

        from apps.accounting.models import VendorBill

        return get_object_or_404(
            VendorBill.objects.select_related("property", "vendor").prefetch_related("payments"),
            pk=pk,
        )

    def get(self, request, pk):
        from django.utils import timezone

        from apps.accounting.forms import VendorPaymentForm

        bill = self._bill(pk)
        return render(
            request,
            self.template_name,
            {
                "bill": bill,
                "payment_form": VendorPaymentForm(initial={"paid_on": timezone.localdate()}),
            },
        )

    def post(self, request, pk):
        from django.contrib import messages

        from apps.accounting.forms import VendorPaymentForm

        bill = self._bill(pk)
        form = VendorPaymentForm(request.POST)
        if form.is_valid():
            try:
                services.pay_vendor_bill(
                    bill,
                    amount=form.cleaned_data["amount"],
                    paid_on=form.cleaned_data["paid_on"],
                    method=form.cleaned_data["method"],
                    reference=form.cleaned_data.get("reference", ""),
                    note=form.cleaned_data.get("note", ""),
                    actor=request.user,
                )
            except ValidationError as exc:
                form.add_error(None, exc.messages[0])
            else:
                messages.success(request, "Vendor payment recorded.")
                return redirect("accounting:bill-detail", pk=bill.pk)
        return render(
            request,
            self.template_name,
            {"bill": bill, "payment_form": form},
        )


class BankingView(ManagerRequiredMixin, View):
    """The primary Banking destination, readable by Operating users."""

    template_name = "management/accounting_banking.html"

    def get(self, request):
        context = workspace.section_context("banking", request)
        context["can_manage_banks"] = request.user.is_admin_or_above
        return render(request, self.template_name, context)


class BankAccountCreateView(CompanyFinanceRequiredMixin, View):
    template_name = "management/accounting_bank_form.html"

    def get(self, request):
        from apps.accounting.forms import BankAccountForm

        return render(request, self.template_name, {"form": BankAccountForm()})

    def post(self, request):
        from django.contrib import messages

        from apps.accounting.forms import BankAccountForm
        from apps.accounting.models import BankAccount

        form = BankAccountForm(request.POST)
        if form.is_valid():
            BankAccount.objects.create(
                name=form.cleaned_data["name"],
                institution=form.cleaned_data["institution"],
                last_four=form.cleaned_data["last_four"],
                kind=form.cleaned_data["kind"],
                chart_account=form.cleaned_data["chart_account"],
            )
            messages.success(request, "Bank account added.")
            return redirect(f"{reverse('accounting:overview')}?section=banking")
        return render(request, self.template_name, {"form": form})


class BankAccountDetailView(CompanyFinanceRequiredMixin, View):
    template_name = "management/accounting_bank_detail.html"

    def _account(self, pk):
        from django.shortcuts import get_object_or_404

        from apps.accounting.models import BankAccount

        return get_object_or_404(
            BankAccount.objects.select_related("chart_account").prefetch_related(
                "movements", "statements"
            ),
            pk=pk,
        )

    def get(self, request, pk):
        from django.utils import timezone

        from apps.accounting.forms import BankMovementForm, BankStatementForm

        bank = self._account(pk)
        return render(
            request,
            self.template_name,
            {
                "bank": bank,
                "movement_form": BankMovementForm(initial={"date": timezone.localdate()}),
                "statement_form": BankStatementForm(),
                "tie": services.bank_control_tie(bank),
            },
        )

    def post(self, request, pk):
        from django.contrib import messages

        from apps.accounting.bank_csv import parse
        from apps.accounting.forms import BankMovementForm, BankStatementForm

        bank = self._account(pk)
        if request.POST.get("action") == "movement":
            form = BankMovementForm(request.POST)
            if form.is_valid():
                services.record_bank_movement(
                    bank,
                    date=form.cleaned_data["date"],
                    kind=form.cleaned_data["kind"],
                    amount=form.cleaned_data["amount"],
                    reference=form.cleaned_data.get("reference", ""),
                    memo=form.cleaned_data.get("memo", ""),
                    actor=request.user,
                )
                messages.success(request, "Bank movement recorded.")
                return redirect("accounting:bank-detail", pk=bank.pk)
        else:
            form = BankStatementForm(request.POST, request.FILES)
            if form.is_valid():
                try:
                    payload = form.cleaned_data["file"].read().decode("utf-8-sig", errors="replace")
                    from apps.accounting import bank_ofx

                    rows = bank_ofx.parse(payload) if bank_ofx.is_ofx(payload) else parse(payload)
                    statement = services.import_bank_statement(
                        bank,
                        period_start=form.cleaned_data["period_start"],
                        period_end=form.cleaned_data["period_end"],
                        opening_balance=form.cleaned_data["opening_balance"],
                        closing_balance=form.cleaned_data["closing_balance"],
                        rows=rows,
                        source_name=form.cleaned_data.get("source_name", ""),
                        actor=request.user,
                    )
                except (ValidationError, UnicodeDecodeError) as exc:
                    messages.error(request, str(exc))
                else:
                    messages.success(request, "Statement imported and auto-matched.")
                    return redirect("accounting:statement-detail", pk=statement.pk)
        return render(
            request,
            self.template_name,
            {
                "bank": bank,
                "movement_form": BankMovementForm(request.POST or None),
                "statement_form": BankStatementForm(request.POST or None, request.FILES or None),
                "tie": services.bank_control_tie(bank),
            },
        )


class BankStatementDetailView(CompanyFinanceRequiredMixin, View):
    template_name = "management/accounting_statement_detail.html"

    def _statement(self, pk):
        from django.shortcuts import get_object_or_404

        from apps.accounting.models import BankStatement

        return get_object_or_404(
            BankStatement.objects.select_related("bank_account", "reconciliation").prefetch_related(
                "lines__matched_journal_line__entry"
            ),
            pk=pk,
        )

    def _rows(self, statement):
        """Each line with the bank movements it could be matched to by hand."""
        from apps.accounting.models import JournalLine, StatementLine

        taken = set(
            StatementLine.objects.exclude(matched_journal_line__isnull=True).values_list(
                "matched_journal_line_id", flat=True
            )
        )
        movements = list(
            JournalLine.objects.select_related("entry")
            .filter(account=statement.bank_account.chart_account)
            .exclude(pk__in=taken)
        )
        rows = []
        for line in statement.lines.all():
            candidates = (
                [
                    movement
                    for movement in movements
                    if movement.debit - movement.credit == line.amount
                ]
                if line.matched_journal_line_id is None
                else []
            )
            rows.append((line, candidates))
        return rows

    def get(self, request, pk):
        statement = self._statement(pk)
        return render(
            request,
            self.template_name,
            {"statement": statement, "rows": self._rows(statement)},
        )

    def post(self, request, pk):
        from django.contrib import messages
        from django.shortcuts import get_object_or_404

        from apps.accounting.models import JournalLine, StatementLine

        statement = self._statement(pk)
        action = request.POST.get("action")
        if action == "match":
            try:
                matched = services.auto_match_statement(statement)
            except ValidationError as exc:
                messages.error(request, " ".join(exc.messages))
            else:
                messages.success(request, f"{matched} line(s) matched.")
        elif action == "manual-match":
            line = get_object_or_404(
                StatementLine, pk=request.POST.get("line"), statement=statement
            )
            journal_line = get_object_or_404(JournalLine, pk=request.POST.get("journal_line"))
            try:
                services.match_statement_line(statement, line, journal_line, actor=request.user)
            except ValidationError as exc:
                messages.error(request, " ".join(exc.messages))
            else:
                messages.success(request, "Statement line matched by hand.")
        elif action == "unmatch":
            line = get_object_or_404(
                StatementLine, pk=request.POST.get("line"), statement=statement
            )
            try:
                services.unmatch_statement_line(statement, line, actor=request.user)
            except ValidationError as exc:
                messages.error(request, " ".join(exc.messages))
            else:
                messages.success(request, "Statement line unmatched.")
        else:
            try:
                services.reconcile_bank_statement(statement, actor=request.user)
            except ValidationError as exc:
                messages.error(request, " ".join(exc.messages))
            else:
                messages.success(request, "Statement reconciled.")
        return redirect("accounting:statement-detail", pk=statement.pk)


def _parse_date(value, fallback):
    from datetime import date

    try:
        return date.fromisoformat(value)
    except TypeError, ValueError:
        return fallback


class JournalExportView(CompanyFinanceRequiredMixin, View):
    def get(self, request, kind):
        from django.http import HttpResponse
        from django.utils import timezone

        from apps.accounting import exports
        from apps.accounting.models import ExportKind

        today = timezone.localdate()
        start = _parse_date(request.GET.get("start"), today.replace(month=1, day=1))
        end = _parse_date(request.GET.get("end"), today)
        if kind == "csv":
            export_kind, content_type, suffix = ExportKind.JOURNAL_CSV, "text/csv", "csv"
        else:
            export_kind, content_type, suffix = ExportKind.JOURNAL_TEXT, "text/plain", "txt"
        try:
            batch, content = exports.create_journal_export(
                kind=export_kind, start=start, end=end, actor=request.user
            )
        except ValidationError as exc:
            from django.contrib import messages

            messages.error(request, " ".join(exc.messages))
            return redirect(f"{reverse('accounting:overview')}?section=accountant-exports")
        response = HttpResponse(content, content_type=content_type)
        response["Content-Disposition"] = f'attachment; filename="journal-{start}-{end}.{suffix}"'
        response["X-Export-Checksum"] = batch.checksum
        return response


# --- the accounting workspace (E20, ADR-039) ---------------------------------


class ReportsRedirectView(ManagerRequiredMixin, View):
    """Accounting's old reports hub: one Reports destination now (ADR-039)."""

    def get(self, request):
        return redirect("reports:index", permanent=True)


class SectionRedirectView(ManagerRequiredMixin, View):
    """An old section URL keeps working: 302 to the canonical workspace section."""

    section = "overview"

    def get(self, request, *args, **kwargs):
        params = request.GET.copy()
        params["section"] = self.section
        return redirect(f"{reverse('accounting:overview')}?{params.urlencode()}")


class AccountingWorkspaceView(ManagerRequiredMixin, View):
    """One shell, six sections and four Tools pages; only the tile changes."""

    template_name = "management/accounting_workspace.html"

    def _admin(self, request):
        return request.user.role in ADMIN_ROLES

    def _context(self, request, section, **overrides):
        context = workspace.section_context(section, request)
        context.update(
            {
                "section": section,
                "section_label": workspace.SECTION_LABELS[section],
                "tabs": workspace.TABS,
                "visible_tabs": None if self._admin(request) else ("income-expenses",),
                "active_tab": workspace.TAB_FOR_SECTION[section],
                "tools": workspace.TOOLS,
                "is_tool_section": section in workspace.TOOL_SECTION_KEYS,
                "can_post_pending": self._admin(request),
                "can_close": self._admin(request),
                "can_manage_tools": self._admin(request),
                "partial_template": f"management/partials/accounting/_{section}.html",
                **overrides,
            }
        )
        return context

    def get(self, request):
        section = request.GET.get("section") or "income-expenses"
        if section == "banking":
            return redirect("banking:index")
        if section in workspace.ALIASES:
            params = request.GET.copy()
            params["section"] = workspace.ALIASES[section]
            return redirect(f"{reverse('accounting:overview')}?{params.urlencode()}")
        if section not in workspace.SECTION_KEYS:
            return redirect(f"{reverse('accounting:overview')}?section=income-expenses")
        if not self._admin(request) and section != "income-expenses":
            return HttpResponseForbidden(
                "Managers may review bills and operating expenses here; journals and "
                "company accounting are restricted."
            )
        return render(request, self.template_name, self._context(request, section))

    def post(self, request):
        if not self._admin(request):
            return HttpResponseForbidden("Company accounting is restricted.")
        section = request.GET.get("section", "")
        if section in workspace.ALIASES:
            if request.method == "POST":
                section = workspace.ALIASES[section]
            else:
                params = request.GET.copy()
                params["section"] = workspace.ALIASES[section]
                return redirect(f"{reverse('accounting:overview')}?{params.urlencode()}")
        if section == "close":
            action = request.POST.get("action", "")
            if action == "post-pending":
                return self._post_pending(request)
            if action == "close":
                return self._post_close(request)
        if section == "owner-equity":
            return self._post_owner(request)
        return redirect(f"{reverse('accounting:overview')}?section=overview")

    def _back(self, section):
        return redirect(f"{reverse('accounting:overview')}?section={section}")

    def _post_pending(self, request):
        from django.contrib import messages

        from apps.audit.models import AuditAction
        from apps.audit.services import record

        if not self._admin(request):
            return HttpResponseForbidden("Only an admin may post pending entries.")
        counts = services.sync_pending()
        record(
            actor=request.user,
            action=AuditAction.ACCOUNTING_SYNC_RUN,
            summary=f"Posted {counts['posted']} pending accounting entries.",
            posted=counts["posted"],
            already=counts["already"],
            skipped=counts["skipped"],
            blocked=counts["blocked"],
            failed=len(counts["failed"]),
        )
        if counts["posted"]:
            messages.success(request, f"{counts['posted']} pending entries posted to the books.")
        else:
            messages.info(request, "Nothing was waiting to be posted.")
        if counts["blocked"]:
            messages.warning(
                request,
                f"{counts['blocked']} entr{'y is' if counts['blocked'] == 1 else 'ies are'} "
                "dated on or before the last period close and were not posted.",
            )
        if counts["failed"]:
            messages.error(
                request,
                f"{len(counts['failed'])} entr{'y' if len(counts['failed']) == 1 else 'ies'} "
                "could not be posted; see Bookkeeping.",
            )
        return self._back("close")

    def _post_owner(self, request):
        from django.contrib import messages

        from apps.accounting.forms import OwnerTransactionForm

        if not self._admin(request):
            return HttpResponseForbidden("Owner equity is restricted to administrators.")
        form = OwnerTransactionForm(request.POST)
        if form.is_valid():
            try:
                services.record_owner_transaction(
                    form.cleaned_data["bank_account"],
                    kind=form.cleaned_data["kind"],
                    amount=form.cleaned_data["amount"],
                    date=form.cleaned_data["date"],
                    note=form.cleaned_data.get("note", ""),
                    actor=request.user,
                )
            except ValidationError as exc:
                form.add_error(None, exc.messages[0])
            else:
                messages.success(request, "Owner transaction recorded.")
                return self._back("owner-equity")
        return render(
            request,
            self.template_name,
            self._context(request, "owner-equity", form=form),
        )

    def _post_close(self, request):
        from django.contrib import messages

        from apps.accounting.forms import ClosingForm

        if not self._admin(request):
            return HttpResponseForbidden("Only an administrator may close the period.")
        form = ClosingForm(request.POST)
        if form.is_valid():
            try:
                journal = services.close_income_and_expense(
                    as_of=form.cleaned_data["as_of"], actor=request.user
                )
            except ValidationError as exc:
                form.add_error(None, exc.messages[0])
            else:
                messages.success(request, "Income and expense closed to equity.")
                return redirect("accounting:journal-detail", pk=journal.pk)
        return render(
            request,
            self.template_name,
            self._context(request, "close", close_form=form),
        )


class ChartAccountDetailView(CompanyFinanceRequiredMixin, View):
    """One account: what it is, what it holds, and the rules that post to it."""

    template_name = "management/accounting_chart_detail.html"

    def get(self, request, code):
        from django.shortcuts import get_object_or_404

        account = get_object_or_404(ChartAccount, code=code)
        lines = (
            JournalLine.objects.filter(account=account)
            .select_related("entry")
            .order_by("-entry__posted_on", "-pk")[:25]
        )
        return render(
            request,
            self.template_name,
            {
                "account": account,
                "balance": services.account_balance(account.code),
                "lines": lines,
                "mappings": account.mappings.all(),
                "active_tab": "tools",
                "tabs": workspace.TABS,
                "tools": workspace.TOOLS,
            },
        )
