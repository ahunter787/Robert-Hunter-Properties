"""Portfolio management screens: properties and their units.

Every view is gated server-side (ADR-003, ADR-005): MANAGER and above read and
edit, hard deletion is ADMIN-only behind a confirmation page, and a property that
still has units cannot be deleted at all - PROTECT makes that a database fact,
not a UI convention.
"""

import logging

from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Prefetch, Q
from django.db.models.deletion import ProtectedError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
    View,
)

from apps.accounts.permissions import AdminRequiredMixin, ManagerRequiredMixin, TenantAreaMixin
from apps.properties.forms import PropertyDeleteConfirmationForm, PropertyForm, UnitForm
from apps.properties.locations import embed_url, external_url
from apps.properties.models import Property, Unit
from apps.properties.signals import remove_banner_file
from apps.properties.workspace import navigation_properties, workspace_context
from apps.responsibilities import services as responsibility_services

logger = logging.getLogger("apps.properties")


# --- Properties -----------------------------------------------------------


class WorkspaceMixin:
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        location = context.get("unit").property if context.get("unit") else context.get("property")
        if isinstance(self, (PropertyListView, UnitListView)):
            properties = context["properties"]
        elif context.get("property") is not None:
            properties = [context["property"]]
        elif location is not None:
            properties = list(navigation_properties().filter(pk=location.pk))
        else:
            properties = []
        context.update(
            workspace_context(
                self.request,
                property=context.get("property"),
                unit=context.get("unit"),
                properties=properties,
            )
        )
        return context


class PropertyListView(ManagerRequiredMixin, WorkspaceMixin, ListView):
    """The portfolio: every property with its unit counts."""

    template_name = "management/property_list.html"
    context_object_name = "properties"
    paginate_by = 25

    def get_queryset(self):
        queryset = (
            navigation_properties()
            .annotate(
                unit_total=Count("units", distinct=True),
                unit_active=Count("units", filter=Q(units__is_active=True), distinct=True),
            )
            .order_by("name")
        )
        search = self.request.GET.get("q", "").strip()
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(street__icontains=search)
                | Q(city__icontains=search)
                | Q(postal_code__icontains=search)
            )
        status = self.request.GET.get("status", "")
        if status == "active":
            queryset = queryset.filter(is_active=True)
        elif status == "inactive":
            queryset = queryset.filter(is_active=False)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search"] = self.request.GET.get("q", "")
        context["status"] = self.request.GET.get("status", "")
        return context


class PropertyCreateView(ManagerRequiredMixin, CreateView):
    model = Property
    form_class = PropertyForm
    template_name = "management/property_form.html"

    def form_valid(self, form):
        response = super().form_valid(form)
        logger.info("property created pk=%s by=%s", self.object.pk, self.request.user.pk)
        messages.success(self.request, f"{self.object.name} was added to the portfolio.")
        return response

    def get_success_url(self):
        return reverse("portfolio:property-detail", args=[self.object.pk])


class PropertyDetailView(ManagerRequiredMixin, WorkspaceMixin, DetailView):
    template_name = "management/property_detail.html"
    context_object_name = "property"

    def get_queryset(self):
        return navigation_properties()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        units = list(self.object.units.all())
        for unit in units:
            unit.workspace_url = context["workspace_unit_urls"][unit.pk]
        context["units"] = units
        context["unit_total"] = len(units)
        context["unit_active"] = sum(1 for unit in units if unit.is_active)
        # The bills this property carries and who is carrying them (E2).
        context["responsibilities"] = responsibility_services.property_overview(self.object)
        context["can_manage_responsibilities"] = self.request.user.is_manager_or_above
        from apps.maintenance.summary import maintenance_summary

        context["maintenance"] = maintenance_summary(self.request.user, property=self.object)
        # Only meaningful when at least one unit records a size; the template hides
        # the line rather than showing "0 sq ft".
        context["unit_square_feet_total"] = sum(unit.square_feet or 0 for unit in units)
        context["total_square_feet"] = self.object.total_square_feet
        context["unassigned_square_feet"] = self.object.unassigned_square_feet
        # Units that are currently under an active lease. Reading this per unit
        # costs one query each; the occupancy rule itself lives in apps.leases.
        context["occupancy"] = [
            {"unit": unit, "lease": unit.current_lease}
            for unit in units
            if unit.current_lease is not None
        ]
        from apps.documents.models import Document

        context["property_documents"] = Document.objects.filter(property=self.object).order_by(
            "-document_date", "-pk"
        )[:12]
        from apps.leases.models import Lease

        context["property_tenancies"] = (
            Lease.objects.filter(unit__property=self.object)
            .select_related("unit")
            .prefetch_related("lease_tenants__person")
            .order_by("-start_date", "-pk")
        )
        from apps.ledger import services as ledger_services

        context["property_past_due"] = sum(
            row.arrears for row in ledger_services.ledger_rows(property_id=self.object.pk)
        )
        # A unit may be vacant today and already let for a later date. The occupancy
        # rule stays ACTIVE-only; this is a pointer, not a second occupancy definition.
        from apps.leases.models import Lease, LeaseStatus

        upcoming = {
            lease.unit_id: lease
            for lease in Lease.objects.filter(
                unit__property=self.object, status=LeaseStatus.FUTURE
            ).order_by("start_date")
        }
        for unit in units:
            unit.upcoming_lease = upcoming.get(unit.pk)
        context["upcoming"] = upcoming
        if self.object.has_map_pin:
            context["map_embed_url"] = embed_url(
                self.object.latitude,
                self.object.longitude,
                settings.GOOGLE_MAPS_EMBED_API_KEY,
            )
            context["map_external_url"] = external_url(self.object.latitude, self.object.longitude)
        return context


class PropertyBannerView(ManagerRequiredMixin, View):
    """Serve a property banner through the application.

    Deliberately not a media URL: uploads are served by a view that checks the
    role first, and the reverse proxy never exposes /media (docs/security.md).
    """

    http_method_names = ["get"]

    def get(self, request, pk):
        property_ = get_object_or_404(Property, pk=pk)
        if not property_.banner_image:
            raise Http404("This property has no banner photo.")

        banner = property_.banner_image
        banner.open("rb")
        response = FileResponse(banner)
        response["Cache-Control"] = "private, no-cache"
        return response


class PropertyUpdateView(ManagerRequiredMixin, UpdateView):
    model = Property
    form_class = PropertyForm
    template_name = "management/property_form.html"

    def post(self, request, *args, **kwargs):
        if request.POST.get("clear_banner") != "1":
            return super().post(request, *args, **kwargs)
        # Clearing a photo must not save or validate unrelated, unfinished edits.
        with transaction.atomic():
            self.object = get_object_or_404(Property.objects.select_for_update(), pk=kwargs["pk"])
            name, storage = self.object.banner_image.name, self.object.banner_image.storage
            self.object.banner_image = None
            self.object.save(update_fields=["banner_image", "updated_at"])
            transaction.on_commit(lambda: remove_banner_file(name, storage))
        messages.success(request, f"Banner photo cleared for {self.object.name}.")
        return redirect("portfolio:property-update", pk=self.object.pk)

    def form_valid(self, form):
        # Read the stored name before the form binds a replacement: a ModelForm
        # mutates its instance during validation.
        previous_banner = (
            Property.objects.filter(pk=self.object.pk)
            .values_list("banner_image", flat=True)
            .first()
            or ""
        )
        storage = self.object.banner_image.storage

        with transaction.atomic():
            response = super().form_valid(form)
            current_banner = self.object.banner_image.name if self.object.banner_image else ""
            if previous_banner and previous_banner != current_banner:
                transaction.on_commit(lambda: remove_banner_file(previous_banner, storage))

        logger.info("property updated pk=%s by=%s", self.object.pk, self.request.user.pk)
        messages.success(self.request, f"{self.object.name} was updated.")
        return response

    def get_success_url(self):
        return reverse("portfolio:property-detail", args=[self.object.pk])


class PropertyToggleActiveView(ManagerRequiredMixin, View):
    """Take a property out of service, or put it back. Reversible by design."""

    http_method_names = ["post"]

    def post(self, request, pk):
        property_ = get_object_or_404(Property, pk=pk)
        property_.is_active = not property_.is_active
        property_.save(update_fields=["is_active"])
        logger.info(
            "property active=%s pk=%s by=%s", property_.is_active, property_.pk, request.user.pk
        )
        if property_.is_active:
            messages.success(request, f"{property_.name} is back in service.")
        else:
            active_units = property_.units.active().count()
            note = f" Its {active_units} in-service unit(s) are unaffected." if active_units else ""
            messages.success(request, f"{property_.name} was taken out of service.{note}")
        return redirect("portfolio:property-detail", pk=property_.pk)


class PropertyDeleteView(AdminRequiredMixin, DeleteView):
    """Hard delete: ADMIN only, behind a confirmation page, refused while units exist."""

    model = Property
    form_class = PropertyDeleteConfirmationForm
    template_name = "management/property_confirm_delete.html"
    context_object_name = "property"
    success_url = reverse_lazy("portfolio:property-list")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["unit_total"] = self.object.units.count()
        return context

    def form_valid(self, form):
        property_ = self.object
        try:
            with transaction.atomic():
                response = super().form_valid(form)
        except ProtectedError:
            messages.error(
                self.request,
                f"{property_.name} still has units, so it cannot be deleted. "
                "Take it out of service instead.",
            )
            return redirect("portfolio:property-detail", pk=property_.pk)
        logger.info(
            "property deleted pk=%s name=%r by=%s",
            property_.pk,
            property_.name,
            self.request.user.pk,
        )
        messages.success(self.request, f"{property_.name} was deleted.")
        return response


# --- Units ----------------------------------------------------------------


class UnitListView(ManagerRequiredMixin, WorkspaceMixin, ListView):
    """Every unit, grouped under the property it belongs to.

    The page is paginated by **property**, not by unit, so the grouping survives
    pagination: a page holds up to 25 properties with all of their matching units,
    which is how the portfolio is actually read. Filters scope both levels — a
    property appears because it has a matching unit, and shows only those units.
    """

    template_name = "management/unit_list.html"
    context_object_name = "properties"
    paginate_by = 25

    def _matching_units(self):
        units = Unit.objects.order_by("identifier")
        search = self.request.GET.get("q", "").strip()
        if search:
            units = units.filter(
                Q(identifier__icontains=search)
                | Q(property__name__icontains=search)
                | Q(property__city__icontains=search)
            )
        status = self.request.GET.get("status", "")
        if status == "active":
            units = units.filter(is_active=True)
        elif status == "inactive":
            units = units.filter(is_active=False)
        return units

    def get_queryset(self):
        units = self._matching_units()
        properties = (
            Property.objects.filter(units__in=units)
            .prefetch_related(Prefetch("units", queryset=units, to_attr="listed_units"))
            .distinct()
            .order_by("name")
        )
        property_id = self.request.GET.get("property", "")
        if property_id.isdigit():
            properties = properties.filter(pk=property_id)
        return properties

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search"] = self.request.GET.get("q", "")
        context["status"] = self.request.GET.get("status", "")
        context["all_properties"] = Property.objects.order_by("name")
        context["selected_property"] = self.request.GET.get("property", "")
        # The page's units, flattened: the summary line reads from this, and it
        # keeps one familiar list for anything that only needs the units.
        context["units"] = [
            unit for property_ in context["properties"] for unit in property_.listed_units
        ]
        for unit in context["units"]:
            unit.workspace_url = context["workspace_unit_urls"][unit.pk]
        return context


class UnitPhotoSaveMixin:
    """Serialize replacement, retaining old bytes until the database commits."""

    def form_valid(self, form):
        from apps.properties.signals import remove_unit_photo

        old = ""
        uploaded = bool(form.files.get("photo"))
        try:
            with transaction.atomic():
                if form.instance.pk:
                    old = Unit.objects.select_for_update().get(pk=form.instance.pk).photo.name
                response = super().form_valid(form)
                current = self.object.photo.name or ""
                if old and old != current:
                    transaction.on_commit(lambda: remove_unit_photo(old, self.object.photo.storage))
                return response
        except Exception:
            new = form.instance.photo
            if uploaded and new and new._committed and new.name != old:
                remove_unit_photo(new.name, new.storage)
            raise


class UnitCreateView(ManagerRequiredMixin, UnitPhotoSaveMixin, CreateView):
    model = Unit
    form_class = UnitForm
    template_name = "management/unit_form.html"

    def get_initial(self):
        initial = super().get_initial()
        property_id = self.request.GET.get("property", "")
        if property_id.isdigit() and Property.objects.active().filter(pk=property_id).exists():
            initial["property"] = int(property_id)
        return initial

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        next_url = self.request.GET.get("next", "")
        if not next_url and self.request.GET.get("property", "").isdigit():
            next_url = reverse(
                "portfolio:property-detail", args=[int(self.request.GET["property"])]
            )
        context["next"] = next_url
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        logger.info("unit created pk=%s by=%s", self.object.pk, self.request.user.pk)
        messages.success(
            self.request,
            f"{self.object.display_name} was added to {self.object.property.name}.",
        )
        return response

    def get_success_url(self):
        return reverse("portfolio:unit-detail", args=[self.object.pk])


class UnitDetailView(ManagerRequiredMixin, WorkspaceMixin, DetailView):
    template_name = "management/unit_detail.html"
    context_object_name = "unit"

    def get_queryset(self):
        return Unit.objects.select_related("property")

    def get_context_data(self, **kwargs):
        from apps.maintenance.summary import maintenance_summary

        context = super().get_context_data(**kwargs)
        context["maintenance"] = maintenance_summary(self.request.user, unit=self.object)
        from apps.leases.models import LeaseStatus

        context["upcoming_lease"] = (
            self.object.leases.filter(status=LeaseStatus.FUTURE).order_by("start_date").first()
        )
        from apps.documents.models import Document
        from apps.leases.models import Lease
        from apps.ledger import services as ledger_services

        context["unit_documents"] = Document.objects.filter(lease__unit=self.object).order_by(
            "-document_date", "-pk"
        )[:12]
        context["unit_tenancies"] = (
            Lease.objects.filter(unit=self.object)
            .select_related("unit")
            .prefetch_related("lease_tenants__person")
            .order_by("-start_date", "-pk")
        )
        context["unit_past_due"] = sum(
            row.arrears for row in ledger_services.ledger_rows(unit_id=self.object.pk)
        )
        context["unit_lease"] = (
            self.object.current_lease
            or self.object.leases.filter(status=LeaseStatus.FUTURE).order_by("start_date").first()
        )
        context["unit_nnn"] = self.object.property.nnn_periods.order_by("-period_start").first()
        context["unit_recoveries"] = responsibility_services.property_overview(self.object.property)
        return context


class UnitPopoutView(ManagerRequiredMixin, DetailView):
    """The HTMX drawer for one unit; a normal link still reaches the unit page."""

    model = Unit
    template_name = "management/_unit_popout.html"
    context_object_name = "unit"
    pk_url_kwarg = "unit_pk"

    def get_queryset(self):
        return Unit.objects.select_related("property")

    def get_object(self, queryset=None):
        unit = super().get_object(queryset)
        if unit.property_id != self.kwargs.get("property_pk"):
            raise Http404("That unit is not in this property.")
        return unit

    def get(self, request, *args, **kwargs):
        if request.headers.get("HX-Request") != "true":
            return redirect("portfolio:unit-detail", pk=kwargs["unit_pk"])
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        unit = self.object
        lease = (
            unit.current_lease or unit.leases.filter(status="FUTURE").order_by("start_date").first()
        )
        context["lease"] = lease
        context["nnn_monthly"] = lease.current_nnn if lease and lease.uses_nnn else 0
        context["recoveries_monthly"] = sum(
            (
                share.monthly_amount
                for row in responsibility_services.property_overview(unit.property)
                for share in row.shares
                if share.unit_id == unit.pk
            ),
            0,
        )
        context["back_url"] = (
            reverse("portfolio:property-detail", args=[unit.property_id])
            + "?open="
            + str(unit.property_id)
        )
        return context


class UnitUpdateView(ManagerRequiredMixin, UnitPhotoSaveMixin, UpdateView):
    model = Unit
    form_class = UnitForm
    template_name = "management/unit_form.html"

    def form_valid(self, form):
        response = super().form_valid(form)
        logger.info("unit updated pk=%s by=%s", self.object.pk, self.request.user.pk)
        messages.success(self.request, f"{self.object.display_name} was updated.")
        return response

    def get_success_url(self):
        target = self.request.POST.get("next") or self.request.GET.get("next")
        if target and url_has_allowed_host_and_scheme(
            target, allowed_hosts={self.request.get_host()}, require_https=self.request.is_secure()
        ):
            return target
        return reverse("portfolio:unit-detail", args=[self.object.pk])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["next"] = self.request.GET.get("next", "")
        return context


class UnitToggleActiveView(ManagerRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        unit = get_object_or_404(Unit, pk=pk)
        unit.is_active = not unit.is_active
        unit.save(update_fields=["is_active"])
        logger.info("unit active=%s pk=%s by=%s", unit.is_active, unit.pk, request.user.pk)
        state = "in service" if unit.is_active else "out of service"
        messages.success(request, f"{unit.display_name} at {unit.property.name} is {state}.")
        return redirect("portfolio:unit-detail", pk=unit.pk)


class UnitDeleteView(AdminRequiredMixin, DeleteView):
    model = Unit
    template_name = "management/unit_confirm_delete.html"
    context_object_name = "unit"
    success_url = reverse_lazy("portfolio:unit-list")

    def form_valid(self, form):
        unit = self.object
        label = unit.label
        try:
            with transaction.atomic():
                response = super().form_valid(form)
        except ProtectedError:
            # Phase 3 attaches leases to units with PROTECT; this is the message
            # staff will see then.
            messages.error(
                self.request,
                f"{label} has records attached to it, so it cannot be deleted. "
                "Take it out of service instead.",
            )
            return redirect("portfolio:unit-detail", pk=unit.pk)
        logger.info("unit deleted pk=%s by=%s", unit.pk, self.request.user.pk)
        messages.success(self.request, f"{label} was deleted.")
        return response


def location_photo_response(photo):
    if not photo:
        raise Http404("No photo is available.")
    try:
        photo.open("rb")
    except FileNotFoundError as error:
        raise Http404("No photo is available.") from error
    response = FileResponse(photo)
    response["Cache-Control"] = "private, max-age=300"
    response["X-Content-Type-Options"] = "nosniff"
    return response


class UnitPhotoView(ManagerRequiredMixin, View):
    http_method_names = ["get"]

    def get(self, request, pk):
        unit = get_object_or_404(Unit, pk=pk)
        return location_photo_response(unit.photo)


class TenantLocationPhotoView(TenantAreaMixin, View):
    http_method_names = ["get"]

    def get(self, request, kind):
        from apps.leases.models import Lease

        lease = Lease.objects.visible_for(request.user)
        if not lease or kind not in ("unit", "property"):
            raise Http404("No photo is available.")
        photo = lease.unit.photo if kind == "unit" else lease.unit.property.banner_image
        return location_photo_response(photo)
