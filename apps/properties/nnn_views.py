"""Blue-sided property NNN worksheets and generation."""

from datetime import date
from urllib.parse import urlencode

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.views import View
from django.views.generic import DetailView, FormView

from apps.accounts.permissions import ManagerRequiredMixin
from apps.properties.forms import NnnSourceDocumentForm, PropertyNnnPeriodForm
from apps.properties.models import PropertyNnnDocument, PropertyNnnPeriod
from apps.properties.nnn import (
    NnnUnitSizeError,
    carry_forward_nnn,
    generate_nnn,
    nnn_charge_blocker,
    preview_nnn,
    reset_nnn,
)


class NnnPeriodListView(ManagerRequiredMixin, View):
    """Compatibility entry: the one worksheet list now lives in Recoveries."""

    def get(self, request):
        params = {"category": "nnn"}
        property_id = request.GET.get("property", "")
        if property_id.isdigit():
            params["property"] = property_id
        return redirect(f"{reverse('responsibilities:overview')}?{urlencode(params)}")


class NnnPeriodCreateView(ManagerRequiredMixin, FormView):
    form_class = PropertyNnnPeriodForm
    template_name = "management/nnn_period_form.html"

    def get_initial(self):
        initial = super().get_initial()
        property_id = self.request.GET.get("property", "")
        if property_id.isdigit():
            from apps.properties.models import Property

            property_obj = Property.objects.filter(pk=property_id).first()
            if property_obj:
                initial["property"] = property_obj
        return initial

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["is_edit"] = False
        return context

    def form_valid(self, form):
        year = form.cleaned_data["nnn_year"]
        period = PropertyNnnPeriod(
            property=form.cleaned_data["property"],
            period_start=date(year, 12, 1),
            period_end=date(year + 1, 11, 30),
            property_tax=form.cleaned_data["property_tax"],
            insurance=form.cleaned_data["insurance"],
            cam_maintenance=form.cleaned_data["cam_maintenance"],
            note=form.cleaned_data["note"],
            created_by=self.request.user,
        )
        try:
            period.full_clean()
            period.save()
        except ValidationError as exc:
            form.add_error(None, " ".join(exc.messages))
            return self.form_invalid(form)
        messages.success(
            self.request, "NNN worksheet created. Review the preview before generating."
        )
        return redirect("portfolio:nnn-detail", pk=period.pk)


class NnnPeriodUpdateView(ManagerRequiredMixin, FormView):
    form_class = PropertyNnnPeriodForm
    template_name = "management/nnn_period_form.html"

    def dispatch(self, request, *args, **kwargs):
        self.period = get_object_or_404(PropertyNnnPeriod, pk=kwargs["pk"])
        if self.period.generated_at is not None:
            messages.error(
                request,
                "This NNN period has been generated and is final. Use a downstream adjustment "
                "for a correction; do not rewrite the worksheet.",
            )
            return redirect("portfolio:nnn-detail", pk=self.period.pk)
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["is_edit"] = True
        context["period"] = self.period
        return context

    def get_initial(self):
        initial = super().get_initial()
        initial["nnn_year"] = self.period.period_start.year
        initial.update(
            property=self.period.property,
            property_tax=self.period.property_tax,
            insurance=self.period.insurance,
            cam_maintenance=self.period.cam_maintenance,
            note=self.period.note,
        )
        return initial

    def form_valid(self, form):
        year = form.cleaned_data["nnn_year"]
        try:
            with transaction.atomic():
                period = type(self.period).objects.select_for_update().get(pk=self.period.pk)
                expected = self.request.POST.get("version", "")
                if expected and period.updated_at.isoformat() != expected:
                    form.add_error(
                        None,
                        "This worksheet changed while you were editing. Reload before saving.",
                    )
                    return self.form_invalid(form)
                period.property = form.cleaned_data["property"]
                period.period_start = date(year, 12, 1)
                period.period_end = date(year + 1, 11, 30)
                period.property_tax = form.cleaned_data["property_tax"]
                period.insurance = form.cleaned_data["insurance"]
                period.cam_maintenance = form.cleaned_data["cam_maintenance"]
                period.note = form.cleaned_data["note"]
                period.full_clean()
                period.save()
        except ValidationError as exc:
            form.add_error(None, " ".join(exc.messages))
            return self.form_invalid(form)
        messages.success(self.request, "NNN worksheet updated.")
        return redirect("portfolio:nnn-detail", pk=self.period.pk)


class NnnPeriodDetailView(ManagerRequiredMixin, DetailView):
    model = PropertyNnnPeriod
    template_name = "management/nnn_period_detail.html"
    context_object_name = "period"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        period = self.object
        if period.generated_at is None:
            try:
                context["preview"] = preview_nnn(
                    period.property,
                    period_start=period.period_start,
                    period_end=period.period_end,
                    property_tax=period.property_tax,
                    insurance=period.insurance,
                    cam_maintenance=period.cam_maintenance,
                )
            except NnnUnitSizeError as exc:
                context["preview_error"] = " ".join(exc.messages)
                context["missing_units"] = exc.units
            except ValidationError as exc:
                context["preview_error"] = " ".join(exc.messages)
        context["source_document_form"] = NnnSourceDocumentForm(period=period)
        if period.generated_at is not None:
            context["reset_blocker"] = nnn_charge_blocker(period)

            start = period.period_end + timezone.timedelta(days=1)
            context["next_start"] = start
            context["next_period"] = PropertyNnnPeriod.objects.filter(
                property=period.property, period_start=start
            ).first()
        return context


class NnnPeriodResetView(ManagerRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        period = get_object_or_404(PropertyNnnPeriod, pk=pk)
        try:
            reset_nnn(period, actor=request.user)
        except ValidationError as exc:
            messages.error(request, " ".join(exc.messages))
        else:
            messages.success(
                request,
                "Generated NNN cleared. Edit the worksheet, then generate again.",
            )
        return redirect("portfolio:nnn-detail", pk=period.pk)


class NnnSourceDocumentView(ManagerRequiredMixin, View):
    """Attach a source document to a worksheet; staff-only and authorized."""

    http_method_names = ["post"]

    def post(self, request, pk):
        from django.contrib import messages

        period = get_object_or_404(PropertyNnnPeriod, pk=pk)
        form = NnnSourceDocumentForm(request.POST, request.FILES, period=period)
        if form.is_valid():
            document = form.save()
            PropertyNnnDocument.objects.create(
                period=period, document=document, kind=form.cleaned_data["kind"]
            )
            messages.success(request, "Source document attached to the worksheet.")
        else:
            messages.error(
                request,
                "The source document could not be attached: " + str(form.errors.as_text()),
            )
        return redirect("portfolio:nnn-detail", pk=period.pk)


class NnnSourceDocumentDetachView(ManagerRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk, document_pk):
        from django.contrib import messages

        period = get_object_or_404(PropertyNnnPeriod, pk=pk)
        link = get_object_or_404(PropertyNnnDocument, period=period, document_id=document_pk)
        link.delete()
        messages.success(request, "Source document detached from the worksheet.")
        return redirect("portfolio:nnn-detail", pk=period.pk)


class NnnPeriodCarryForwardView(ManagerRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        period = get_object_or_404(PropertyNnnPeriod, pk=pk)
        try:
            next_period = carry_forward_nnn(period, actor=request.user)
        except ValidationError as exc:
            messages.error(request, " ".join(exc.messages))
            return redirect("portfolio:nnn-detail", pk=period.pk)
        messages.success(
            request,
            "Next NNN worksheet drafted from the previous period. Review it before generating.",
        )
        return redirect("portfolio:nnn-detail", pk=next_period.pk)


class NnnPeriodGenerateView(ManagerRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        period = get_object_or_404(PropertyNnnPeriod, pk=pk)
        try:
            generate_nnn(period, actor=request.user)
        except ValidationError as exc:
            messages.error(request, " ".join(exc.messages))
        else:
            messages.success(
                request,
                "NNN generated. Lease amounts are staged; no tenant charges were posted.",
            )
        return redirect("portfolio:nnn-detail", pk=period.pk)
