"""The accounting section strip, usable from the workspace and from drill-down pages."""

from django import template
from django.urls import reverse

from apps.accounting.workspace import TABS

register = template.Library()


@register.inclusion_tag("management/partials/accounting/_tabs_links.html", takes_context=True)
def accounting_tabs(context, active_tab, visible_tabs=None):
    request = context.get("request")
    if visible_tabs is None and request is not None:
        if not request.user.is_admin_or_above:
            visible_tabs = ("income-expenses",)
    tabs = TABS
    if visible_tabs is not None:
        tabs = tuple(tab for tab in TABS if tab[0] in visible_tabs)
    return {
        "tabs": tabs,
        "active_tab": active_tab,
        "workspace_url": reverse("accounting:overview"),
        "banking_url": reverse("banking:index"),
    }
