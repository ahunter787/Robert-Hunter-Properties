"""Role-aware navigation; never a substitute for endpoint authorization."""

from django.urls import reverse

DOMAIN_LABELS = {
    "overview": "Overview",
    "landlord": "Landlord",
    "business": "Business Operations",
    "admin": "Administration",
}


def _nav_unread(user):
    """One small, authorized count for the Messages badge."""
    if not (user.is_active and (user.is_tenant or user.is_manager_or_above)):
        return 0
    try:
        from apps.communications.summary import communications_summary

        summary = communications_summary(user)
    except Exception:  # pragma: no cover - a broken optional summary must not break the shell
        return 0
    return summary["unread"] if summary else 0


def _item(key, label, route, active, unread):
    return {
        "key": key,
        "label": label,
        "url": reverse(route),
        "active": key == active,
        "badge": unread if key == "inbox" and unread else 0,
        "badge_label": f"{unread} unread message{'s' if unread != 1 else ''}",
    }


def _resolve(request):
    """Return the page domain and active primary destination for this request."""
    match = request.resolver_match
    namespace = match.namespace if match else ""
    name = match.url_name if match else ""

    if namespace == "manage" and name == "home":
        view = request.session.get("overview_view", "operations")
        domain = "business" if view == "business" else "landlord"
        return domain, "overview", namespace, name
    if namespace == "manage" and name == "finances":
        return "business", "banking", namespace, name
    if namespace == "manage" and name == "dashboard-detail":
        view = request.session.get("overview_view", "operations")
        return ("business" if view == "business" else "landlord", "overview", namespace, name)

    if namespace == "portfolio":
        if name.startswith("nnn-"):
            return "business", "recoveries", namespace, name
        return "landlord", "properties", namespace, name
    origin = request.GET.get("from") or request.session.get("tenancy_origin", "")
    if namespace == "leases":
        if origin == "queue":
            return "landlord", "rent-payments", namespace, name
        return "landlord", "tenancies", namespace, name
    if namespace == "ledger":
        if origin == "tenancies":
            return "landlord", "tenancies", namespace, name
        return "landlord", "rent-payments", namespace, name
    if namespace == "maintenance":
        return "landlord", "maintenance", namespace, name
    if namespace in ("communications",):
        return "landlord", "inbox", namespace, name
    if namespace == "responsibilities":
        return "business", "recoveries", namespace, name
    if namespace == "banking":
        return "business", "banking", namespace, name
    if namespace == "accounting":
        if name == "banking" or name.startswith("bank-") or name.startswith("statement-"):
            return "business", "banking", namespace, name
        if name.startswith("report-"):
            return "business", "reports", namespace, name
        return "business", "accounting", namespace, name
    if namespace == "reports":
        if name == "search":
            return "admin", None, namespace, name
        return "business", "reports", namespace, name
    if namespace in ("documents", "contacts", "timeline", "insurance"):
        return "admin", None, namespace, name
    if namespace == "accounts" and name not in ("home", "login"):
        return "admin", None, namespace, name
    if namespace == "manage":
        return "admin", None, namespace, name
    return "landlord", None, namespace, name


def _tenant_groups(user, unread, active):
    rows = [
        ("", [("dashboard", "Dashboard", "accounts:home")]),
        (
            "Tenancy",
            [
                ("lease", "Lease", "tenancy:lease"),
                ("timeline", "Timeline", "tenant_timeline:timeline"),
                ("insurance", "Insurance", "tenant_insurance:insurance"),
            ],
        ),
        ("Money", [("payments", "Payments", "payments:home")]),
        (
            "Home",
            [
                ("maintenance", "Maintenance", "tenant_maintenance:list"),
                ("documents", "Documents", "tenant_documents:list"),
            ],
        ),
        (
            "Inbox",
            [
                ("communications", "Messages", "tenant_communications:index"),
                ("announcements", "Announcements", "tenant_communications:announcements"),
            ],
        ),
    ]
    return _groups_from_rows(rows, unread, active)


def _groups_from_rows(rows, unread, active=None):
    groups = []
    flat = []
    for title, entries in rows:
        items = []
        for key, label, route in entries:
            item = _item(key, label, route, active, unread)
            items.append(item)
            flat.append(item)
        groups.append({"title": title, "items": items})
    return groups, flat


def portal_navigation(request):
    user = request.user
    if not user.is_authenticated:
        return {"portal_shell": False}

    unread = _nav_unread(user)
    if user.is_tenant:
        namespace = request.resolver_match.namespace if request.resolver_match else ""
        name = request.resolver_match.url_name if request.resolver_match else ""
        if namespace == "tenant_communications" and name == "announcements":
            tenant_active = "communications"
        elif namespace == "accounts" and name == "home":
            tenant_active = "dashboard"
        else:
            tenant_active = {
                "tenancy": "lease",
                "tenant_timeline": "timeline",
                "tenant_insurance": "insurance",
                "payments": "payments",
                "tenant_maintenance": "maintenance",
                "tenant_documents": "documents",
                "tenant_communications": "communications",
            }.get(namespace)
        groups, flat = _tenant_groups(user, unread, tenant_active)
        return {
            "portal_shell": True,
            "workspace": "operations",
            "portal_active": tenant_active,
            "portal_nav": flat,
            "portal_groups": groups,
            "portal_domains": [],
            "portal_overview_item": None,
            "portal_domain": "tenant",
            "portal_domain_label": "Tenant",
            "portal_settings_links": [],
            "portal_is_tenant": True,
            "portal_unread": unread,
            "portfolio_units_active": False,
        }

    domain, active, namespace, name = _resolve(request)
    if not user.is_manager_or_above:
        groups, flat = _groups_from_rows(
            [("", [("maintenance", "Assigned work", "maintenance:list")])], unread
        )
        return {
            "portal_shell": True,
            "workspace": "operations",
            "portal_active": active,
            "portal_nav": flat,
            "portal_groups": groups,
            "portal_domains": [],
            "portal_overview_item": None,
            "portal_domain": "landlord",
            "portal_domain_label": "Landlord",
            "portal_settings_links": [],
            "portal_is_tenant": False,
            "portal_unread": unread,
            "portfolio_units_active": False,
        }

    overview_item = {
        "key": "overview",
        "label": "Overview",
        "url": reverse("manage:home"),
        "active": active == "overview",
        "badge": 0,
        "badge_label": "",
    }
    landlord_rows = [
        ("properties", "Properties", "portfolio:property-list"),
        ("tenancies", "Tenancies", "leases:lease-list"),
        ("rent-payments", "Rent & Payments", "ledger:overview"),
        ("maintenance", "Maintenance", "maintenance:list"),
        ("inbox", "Inbox", "communications:index"),
    ]
    landlord_items = [
        _item(key, label, route, active, unread) for key, label, route in landlord_rows
    ]

    business_rows = [
        ("banking", "Banking", "banking:index"),
        ("recoveries", "Recoveries", "responsibilities:overview"),
        ("accounting", "Accounting", "accounting:overview"),
        ("reports", "Reports", "reports:index"),
    ]
    business_items = [
        _item(key, label, route, active, unread) for key, label, route in business_rows
    ]

    domains = [
        {"key": "landlord", "label": "Landlord", "items": landlord_items},
        {"key": "business", "label": "Business Operations", "items": business_items},
    ]
    flat = [overview_item, *landlord_items, *business_items]

    settings_links = [
        {"key": "account", "label": "My Account", "url": reverse("accounts:profile")},
    ]
    if user.is_manager_or_above:
        settings_links.append(
            {"key": "team", "label": "Tenant Accounts", "url": reverse("manage:account-list")}
        )
    if user.is_admin_or_above or getattr(user, "is_team_member", False):
        settings_links.append(
            {"key": "activity", "label": "Activity log", "url": reverse("manage:activity")}
        )
    if user.is_staff:
        settings_links.append(
            {"key": "site-admin", "label": "Site administration", "url": reverse("admin:index")}
        )

    workspace = "business" if domain == "business" else "operations"
    return {
        "portal_shell": True,
        "workspace": workspace,
        "portal_active": active,
        "portal_nav": flat,
        "portal_groups": [
            {"title": "Landlord", "domain": "landlord", "items": landlord_items},
            {"title": "Business Operations", "domain": "business", "items": business_items},
        ],
        "portal_domains": domains,
        "portal_overview_item": overview_item,
        "portal_domain": domain,
        "portal_domain_label": (
            "Overview" if active == "overview" else DOMAIN_LABELS.get(domain, "Administration")
        ),
        "portal_settings_links": settings_links,
        "portal_search_url": reverse("reports:search"),
        "portal_is_tenant": False,
        "portal_unread": unread,
        "portfolio_units_active": namespace == "portfolio" and name.startswith("unit-"),
    }
