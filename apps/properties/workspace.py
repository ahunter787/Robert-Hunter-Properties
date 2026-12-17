"""Read-only workspace projections and validated, addressable navigation preferences."""

from urllib.parse import urlencode

from django.db.models import Prefetch, Q
from django.urls import reverse
from django.utils import timezone

from apps.documents.models import Document
from apps.leases.models import Lease
from apps.maintenance.models import MaintenanceRequest
from apps.properties.models import Property, PropertyNnnPeriod, Unit
from apps.properties.nnn import allocation_for_period
from apps.responsibilities.models import PropertyResponsibility, ResponsibilityCycle
from apps.responsibilities.services import property_overview

SECTIONS = ("overview", "lease", "recoveries", "documents", "maintenance")


def navigation_properties():
    leases = Lease.objects.current().prefetch_related(
        "lease_tenants__person", "lease_tenants__tenant"
    )
    units = Unit.objects.prefetch_related(
        Prefetch("leases", queryset=leases, to_attr="workspace_leases"), "amenities"
    ).order_by("identifier")
    nnn_periods = PropertyNnnPeriod.objects.prefetch_related(
        "shares__unit", "shares__lease"
    ).order_by("property_id", "-period_start", "-pk")
    cycles = ResponsibilityCycle.objects.prefetch_related("shares__unit").order_by("starts_on")
    responsibilities = PropertyResponsibility.objects.prefetch_related(
        Prefetch("cycles", queryset=cycles)
    )
    return Property.objects.prefetch_related(
        Prefetch("units", queryset=units),
        "amenities",
        Prefetch("responsibilities", queryset=responsibilities),
        Prefetch(
            "nnn_periods",
            queryset=nnn_periods,
            to_attr="workspace_nnn_periods",
        ),
    )


def _recovery_summary(property_obj):
    rows = []
    for row in property_overview(property_obj):
        cycle = row.current_cycle or row.next_cycle
        rows.append(
            {
                "label": row.responsibility.label,
                "category": row.responsibility.get_category_display(),
                "building": row.monthly_total,
                "tenants": row.allocated_monthly,
                "rhp": row.landlord_monthly,
                "status": (
                    "Current"
                    if row.current_cycle
                    else "Upcoming"
                    if row.next_cycle
                    else "Not staged"
                ),
                "cycle": cycle,
                "shares": row.shares,
            }
        )
    return rows


def workspace_context(request, *, property=None, unit=None, properties=None):
    location = unit.property if unit else property
    rows = list(properties if properties is not None else navigation_properties())
    # The list preserves expansion outside the current filtered/paginated results;
    # a single record only needs its own location.
    valid = (
        {str(pk) for pk in Property.objects.values_list("pk", flat=True)}
        if properties is None
        else {str(p.pk) for p in rows}
    )
    key = f"properties-expanded:{request.user.pk}"
    explicit = "open" in request.GET
    raw = request.GET.get("open", "") if explicit else request.session.get(key, "")
    opened = set(str(raw).split(",")[:200]) & valid
    if location and not explicit:
        opened.add(str(location.pk))
    request.session[key] = ",".join(sorted(opened))
    section = request.GET.get("section", "overview")
    if section == "details":
        section = "overview"
    if section not in SECTIONS:
        section = "overview"
    state = {k: request.GET[k] for k in ("q", "status", "page", "property") if k in request.GET}

    def url(route, pk=None, *, open_ids=None, local="overview"):
        params = {**state, "open": ",".join(sorted(opened if open_ids is None else open_ids))}
        if local != "overview":
            params["section"] = local
        return reverse(route, args=[pk] if pk is not None else []) + "?" + urlencode(params)

    for p in rows:
        pid = str(p.pk)
        p.workspace_open = pid in opened
        p.workspace_url = url("portfolio:property-detail", p.pk, open_ids=opened | {pid})
        p.workspace_units = list(p.units.all())
        p.workspace_occupied = 0
        p.workspace_active_units = 0
        p.workspace_vacant_units = 0
        p.workspace_out_of_service_units = 0
        p.workspace_square_feet = p.total_square_feet or 0
        p.workspace_unit_square_feet = 0
        for u in p.workspace_units:
            if hasattr(u, "workspace_leases"):
                current = u.workspace_leases[0] if u.workspace_leases else None
            else:
                current = u.current_lease
            u.__dict__["current_lease"] = current
            u.workspace_occupied = bool(u.is_active and current)
            u.workspace_vacant = bool(u.is_active and current is None)
            u.workspace_url = url("portfolio:unit-detail", u.pk, open_ids=opened | {pid})
            u.workspace_popout_url = (
                reverse("portfolio:unit-popout", args=[p.pk, u.pk])
                + "?"
                + urlencode({"open": ",".join(sorted(opened | {pid}))})
            )
            p.workspace_occupied += u.workspace_occupied
            p.workspace_active_units += bool(u.is_active)
            p.workspace_vacant_units += u.workspace_vacant
            p.workspace_out_of_service_units += bool(not u.is_active)
            p.workspace_unit_square_feet += u.square_feet or 0
        periods = getattr(p, "workspace_nnn_periods", None) or []
        today = timezone.localdate()
        p.workspace_nnn = next(
            (period for period in periods if period.period_start <= today <= period.period_end),
            periods[0] if periods else None,
        )
        p.workspace_nnn_upcoming = next(
            (period for period in periods if period.period_start > today),
            None,
        )
        p.workspace_nnn_tenant = 0
        p.workspace_nnn_rhp = 0
        p.workspace_nnn_status = ""
        if p.workspace_nnn is not None:
            try:
                allocation = allocation_for_period(p.workspace_nnn)
            except Exception:
                # A property mid-edit may not have every unit area yet. The card
                # shows an unavailable state rather than inventing a split.
                allocation = None
            if allocation is not None:
                p.workspace_nnn_tenant = allocation.tenant_monthly
                p.workspace_nnn_rhp = allocation.rhp_monthly
                p.workspace_nnn_status = allocation.status
                if allocation.status == "Generated" and p.workspace_nnn.period_end < today:
                    p.workspace_nnn_status = "Ended · new period needed"
        p.workspace_unassigned_square_feet = p.unassigned_square_feet
        p.workspace_recoveries = _recovery_summary(p)
    result = {
        "workspace_properties": rows,
        "workspace_unit_urls": {u.pk: u.workspace_url for p in rows for u in p.workspace_units},
        "workspace_section": section,
        "workspace_location": location,
    }
    if location and not unit:
        result["workspace_card"] = next((p for p in rows if p.pk == location.pk), None)
    if location:
        route = "portfolio:unit-detail" if unit else "portfolio:property-detail"
        pk = unit.pk if unit else location.pk
        result["workspace_tabs"] = [
            {"label": label, "url": url(route, pk, local=value), "active": section == value}
            for value, label in zip(
                SECTIONS,
                ("Overview", "Lease & tenant", "Recoveries", "Files", "Maintenance"),
                strict=True,
            )
        ]
        if section == "maintenance":
            requests = MaintenanceRequest.objects.visible_to(request.user).filter(property=location)
            result["workspace_requests"] = requests.filter(unit=unit) if unit else requests
        if section == "documents":
            documents = (
                Document.objects.for_staff()
                .filter(Q(property=location) | Q(lease__unit__property=location))
                .distinct()
            )
            result["workspace_documents"] = (
                documents.filter(lease__unit=unit) if unit else documents
            )
        if section == "recoveries":
            recoveries = property_overview(location)
            if unit:
                for row in recoveries:
                    row.shares = [share for share in row.shares if share.unit.pk == unit.pk]
            result["workspace_recoveries"] = recoveries
    return result
