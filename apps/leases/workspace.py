"""Read-only navigation for a lease; URL state never grants access."""

from urllib.parse import urlencode

from django.urls import reverse

SECTIONS = (
    ("ledger", "Rent & Payments"),
    ("terms", "Terms"),
    ("rent", "Rent schedule"),
    ("tenants", "Tenants"),
    ("documents", "Documents"),
    ("insurance", "Insurance"),
    ("history", "History"),
)


def sections_for(lease):
    """Ended tenancies gain the Move-out home next to their money."""
    if lease.status == "ENDED":
        return (SECTIONS[0], ("move-out", "Move-out")) + SECTIONS[1:]
    return SECTIONS


def workspace_context(request, lease, *, section=None):
    sections = sections_for(lease)
    section = section or request.GET.get("section", "ledger")
    if section not in dict(sections):
        section = "ledger"
    # Carry only bounded, recognized list filters. Never accept a return URL.
    filters = {}
    for key in ("q", "status", "expiring", "page"):
        value = request.GET.get(key, "")[:200]
        if value:
            filters[key] = value
    base = reverse("leases:lease-detail", args=[lease.pk])
    financial_filters = {}
    for key, valid in (("sort", ("newest", "oldest")), ("history", ("year", "all"))):
        value = request.GET.get(key)
        if value in valid:
            financial_filters[key] = value
    return {
        "lease_section": section,
        "lease_list_filters": filters,
        "lease_tabs": [
            {
                "label": label,
                "active": section == key,
                "url": base + "?" + urlencode({**filters, **financial_filters, "section": key}),
            }
            for key, label in sections
        ],
    }
