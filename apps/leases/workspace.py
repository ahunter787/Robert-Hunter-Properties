"""Read-only navigation for a lease; URL state never grants access."""

from urllib.parse import urlencode

from django.urls import reverse

SECTIONS = (
    ("overview", "Overview"),
    ("lease", "Lease"),
    ("money", "Rent & Payments"),
    ("documents", "Documents"),
    ("history", "History"),
)

#: Old section names remain valid deep links. They normalize to the five local
#: sections; the old part of the link is carried as a bounded subview.
ALIASES = {
    "ledger": ("money", ""),
    "terms": ("lease", "terms"),
    "rent": ("lease", "schedule"),
    "tenants": ("lease", "tenants"),
    "insurance": ("documents", "insurance"),
}

SUBVIEWS = {
    "lease": ("terms", "schedule", "tenants"),
    "documents": ("files", "insurance"),
}

ORIGINS = ("tenancies", "queue", "unit")
ORIGIN_SESSION_KEY = "tenancy_origin"
ORIGIN_FILTERS_SESSION_KEY = "tenancy_origin_filters"


def sections_for(lease):
    """Ended tenancies gain Move-out after the normal sections."""
    if lease.status == "ENDED":
        return SECTIONS + (("move-out", "Move-out"),)
    return SECTIONS


def normalize(section, view=""):
    """Return the canonical section and bounded subview."""
    if section in ALIASES:
        section, implied_view = ALIASES[section]
        view = view or implied_view
    if section not in dict(SECTIONS) and section != "move-out":
        section = "overview"
    allowed = SUBVIEWS.get(section, ())
    if view not in allowed:
        view = allowed[0] if allowed else ""
    return section, view


def _filters(request):
    filters = {}
    for key in ("q", "status", "expiring", "archived", "page", "arrears", "property"):
        value = request.GET.get(key, "")[:200]
        if value:
            filters[key] = value
    origin = request.GET.get("from", "")
    if origin in ORIGINS:
        filters["from"] = origin
    if origin == "unit":
        unit = request.GET.get("unit", "")
        if unit.isdigit():
            filters["unit"] = unit
    for key, valid in (("sort", ("newest", "oldest")), ("history", ("year", "all"))):
        value = request.GET.get(key)
        if value in valid:
            filters[key] = value
    return filters


def _back_url(lease, filters):
    origin = filters.get("from")
    if origin == "tenancies":
        params = {
            key: filters[key]
            for key in ("q", "status", "expiring", "archived", "page")
            if filters.get(key)
        }
        base = reverse("leases:lease-list") + ("?" + urlencode(params) if params else "")
        return f"{base}#tenancy-{lease.pk}"
    if origin == "queue":
        params = {
            key: filters[key]
            for key in ("q", "status", "arrears", "archived", "property", "page")
            if filters.get(key)
        }
        base = reverse("ledger:overview") + ("?" + urlencode(params) if params else "")
        return f"{base}#ledger-{lease.pk}"
    if origin == "unit":
        return reverse("portfolio:unit-detail", args=[lease.unit_id])
    return reverse("leases:lease-list")


def workspace_context(request, lease, *, section=None, default_section="overview"):
    sections = sections_for(lease)
    raw_section = section or request.GET.get("section", default_section)
    raw_view = request.GET.get("view", "")
    section, view = normalize(raw_section, raw_view)
    lease_focus = view if (raw_view or raw_section in ALIASES) else ""
    if section == "move-out" and lease.status != "ENDED":
        section = "overview"
    filters = _filters(request)
    explicit_origin = request.GET.get("from")
    if explicit_origin in ORIGINS:
        request.session[ORIGIN_SESSION_KEY] = explicit_origin
        request.session[ORIGIN_FILTERS_SESSION_KEY] = {
            key: value for key, value in filters.items() if key not in ("from", "unit")
        }
    elif "from" not in filters:
        remembered = request.session.get(ORIGIN_SESSION_KEY, "")
        if remembered in ORIGINS:
            filters["from"] = remembered
            for key, value in request.session.get(ORIGIN_FILTERS_SESSION_KEY, {}).items():
                filters.setdefault(key, value)
    base = reverse("leases:lease-detail", args=[lease.pk])

    def tab_url(key):
        return base + "?" + urlencode({**filters, "section": key})

    tabs = [
        {
            "key": key,
            "label": label,
            "active": section == key,
            "url": tab_url(key),
        }
        for key, label in sections
    ]
    return {
        "lease_section": section,
        "lease_view": view,
        "lease_focus": lease_focus,
        "lease_list_filters": filters,
        "lease_origin": filters.get("from", ""),
        "lease_back_url": _back_url(lease, filters),
        "lease_tabs": tabs,
    }
