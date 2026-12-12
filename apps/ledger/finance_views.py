"""Manager-only plain-form financial reviews; no preview writes."""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views import View

from apps.accounts.permissions import ManagerRequiredMixin
from apps.audit.models import AuditAction
from apps.audit.services import record as audit_record
from apps.common.forms import StyledForm
from apps.leases.models import Lease
from apps.ledger import deposits, statements
from apps.ledger import finance_reviews as reviews
from apps.ledger.forms import DepositForm, ForwardingAddressForm, IssueStatementForm
from apps.ledger.services import build_ledger


class ReasonForm(StyledForm):
    reason = forms.CharField(max_length=1000, widget=forms.Textarea(attrs={"rows": 3}))


def origin_back_url(lease, origin):
    if origin == "move-out":
        return reverse("leases:lease-move-out", args=[lease.pk])
    if origin == "statement":
        return reverse("ledger:move-out", args=[lease.pk])
    return reverse("ledger:lease-ledger", args=[lease.pk])


def origin_redirect(request, lease):
    """Return to the supported caller, never an arbitrary URL."""
    origin = request.GET.get("origin") or request.POST.get("origin")
    if origin == "move-out":
        return redirect("leases:lease-move-out", pk=lease.pk)
    if origin == "statement":
        return redirect("ledger:move-out", pk=lease.pk)
    return redirect("ledger:lease-ledger", pk=lease.pk)


class FinancialReviewView(ManagerRequiredMixin, View):
    action = "apply"
    correcting = False

    def get(self, request, pk, application=None):
        return self.handle(request, pk, application)

    def post(self, request, pk, application=None):
        return self.handle(request, pk, application)

    def handle(self, request, pk, application):
        lease = get_object_or_404(Lease.objects.select_related("unit__property"), pk=pk)
        ledger = build_ledger(lease)
        initial = {
            "first_due": timezone.localdate(),
            "agreed_on": timezone.localdate(),
            "mode": "single",
        }
        if ledger.repayment_plans:
            plan = ledger.repayment_plans[-1]
            initial.update(
                mode="monthly" if plan.monthly_amount else "single",
                first_due=plan.first_due,
                monthly_amount=plan.monthly_amount,
                agreement_source=plan.agreement_source,
                explanation=plan.explanation,
            )
        if self.action == "plan":
            form = reviews.RepaymentForm(request.POST or None, initial=initial)
            if self.correcting:
                form.fields["correction_direction"].required = True
                form.fields["correction_amount"].required = True
            else:
                form.fields.pop("correction_direction")
                form.fields.pop("correction_amount")
        elif self.action == "undo":
            form = ReasonForm(request.POST or None)
        else:
            form = reviews.CreditForm(request.POST or None, ledger=ledger)
        review = None
        error = None
        if request.method == "POST":
            try:
                if request.POST.get("action") == "confirm":
                    # A token from another financial workflow cannot be submitted here.
                    from django.core import signing

                    try:
                        payload = signing.loads(
                            request.POST.get("review_token", ""), salt=reviews.SALT, max_age=1800
                        )
                    except signing.BadSignature as exc:
                        raise ValidationError(reviews.STALE) from exc
                    if payload.get("action") != self.action or (
                        self.action == "undo" and payload.get("application") != application
                    ):
                        raise ValidationError(reviews.STALE)
                    if (
                        self.action == "plan"
                        and bool(payload["plan"]["data"].get("correction_direction"))
                        != self.correcting
                    ):
                        raise ValidationError(reviews.STALE)
                    reviews.confirm(pk, token=request.POST["review_token"], actor=request.user)
                    messages.success(
                        request, "Financial update confirmed. No money was transferred."
                    )
                    return origin_redirect(request, lease)
                if request.POST.get("action") == "review" and form.is_valid():
                    review = reviews.prepare(
                        lease,
                        actor=request.user,
                        action=self.action,
                        data=form.cleaned_data,
                        application=application,
                    )
            except ValidationError as exc:
                error = " ".join(exc.messages)
        return render(
            request,
            "management/financial_review.html",
            {
                "lease": lease,
                "ledger": ledger,
                "form": form,
                "review": reviews.display_review(review),
                "error": error,
                "action_kind": self.action,
                "origin": request.GET.get("origin") or request.POST.get("origin"),
                "back_url": origin_back_url(
                    lease, request.GET.get("origin") or request.POST.get("origin")
                ),
                "title": "Correct starting debt and review repayments"
                if self.correcting
                else {
                    "apply": "Apply available credit",
                    "undo": "Undo credit application",
                    "plan": "Starting-debt payment dates",
                }[self.action],
            },
        )


class DepositView(ManagerRequiredMixin, View):
    """Record one deposit fact; the register is the audit-able answer to "what is held?"."""

    def get(self, request, pk):
        return self.handle(request, pk)

    def post(self, request, pk):
        return self.handle(request, pk)

    def handle(self, request, pk):
        lease = get_object_or_404(Lease.objects.select_related("unit__property"), pk=pk)
        form = DepositForm(
            request.POST or None,
            lease=lease,
            initial={"date": timezone.localdate(), "kind": "RECEIVED"},
        )
        error = None
        if request.method == "POST" and form.is_valid():
            try:
                deposits.record(
                    lease,
                    kind=form.cleaned_data["kind"],
                    amount=form.cleaned_data.get("amount") or 0,
                    date=form.cleaned_data["date"],
                    method=form.cleaned_data.get("method", ""),
                    reference=form.cleaned_data.get("reference", ""),
                    reason=form.cleaned_data.get("reason", ""),
                    evidence=form.cleaned_data.get("evidence"),
                    actor=request.user,
                )
            except ValidationError as exc:
                error = " ".join(exc.messages)
            else:
                messages.success(request, "The security deposit record was added.")
                return origin_redirect(request, lease)
        return render(
            request,
            "management/deposit.html",
            {
                "lease": lease,
                "form": form,
                "error": error,
                "origin": request.GET.get("origin") or request.POST.get("origin"),
                "back_url": origin_back_url(
                    lease, request.GET.get("origin") or request.POST.get("origin")
                ),
                "entries": deposits.entries(lease),
                "held": deposits.held(lease),
                "agreed": lease.deposit,
            },
        )


class MoveOutStatementView(ManagerRequiredMixin, View):
    """The final accounting: what was owed, paid, withheld and returned (E5, ADR-031)."""

    template_name = "management/move_out_statement.html"

    def get(self, request, pk):
        return self.handle(request, pk)

    def post(self, request, pk):
        return self.handle(request, pk)

    def handle(self, request, pk):
        from django.db import transaction

        lease = get_object_or_404(Lease.objects.select_related("unit__property"), pk=pk)
        if lease.status != "ENDED":
            messages.error(request, "The move-out statement belongs to a tenancy that has ended.")
            return redirect("leases:lease-detail", pk=lease.pk)
        from apps.leases import services as lease_services

        settlement_blockers = lease_services.settlement_blockers(lease)
        if request.method == "POST" and request.POST.get("action") == "address":
            form = ForwardingAddressForm(request.POST)
            if form.is_valid():
                with transaction.atomic():
                    locked = Lease.objects.select_for_update().get(pk=pk)
                    locked.forwarding_address = form.cleaned_data["forwarding_address"].strip()
                    locked.save(update_fields=["forwarding_address", "updated_at"])
                    audit_record(
                        request.user,
                        AuditAction.MOVE_OUT_DETAILS_UPDATED,
                        obj=locked,
                        lease=locked,
                        summary=f"Forwarding address recorded for {locked.unit.label}",
                        forwarding_address=locked.forwarding_address,
                    )
                messages.success(request, "The forwarding address was saved.")
                return redirect("ledger:move-out", pk=pk)
        elif request.method == "POST" and request.POST.get("action") == "issue":
            issue_form = IssueStatementForm(request.POST)
            if issue_form.is_valid():
                try:
                    statements.issue(
                        lease, actor=request.user, note=issue_form.cleaned_data["note"]
                    )
                except ValidationError as exc:
                    messages.error(request, " ".join(exc.messages))
                else:
                    messages.success(request, "The final statement was recorded as issued.")
                return redirect("ledger:move-out", pk=pk)

        statement = statements.attach_issued(statements.build(lease))
        from apps.ledger import finance_reviews

        return render(
            request,
            self.template_name,
            {
                "lease": lease,
                "statement": statement,
                "address_form": ForwardingAddressForm(
                    initial={"forwarding_address": lease.forwarding_address}
                ),
                "issue_form": IssueStatementForm(),
                "last_issued": statements.latest(lease),
                "retained_deposit_ready": finance_reviews.retained_deposit_ready(lease),
                "settlement_blockers": settlement_blockers,
            },
        )
