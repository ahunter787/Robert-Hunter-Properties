"""The accounting section strip, usable from the workspace and from drill-down pages."""

from django import template

from apps.accounting.workspace import TABS

register = template.Library()


@register.inclusion_tag("management/partials/accounting/_tabs_links.html")
def accounting_tabs(active_tab, visible_tabs=None):
    tabs = TABS
    if visible_tabs is not None:
        tabs = tuple(tab for tab in TABS if tab[0] in visible_tabs)
    return {"tabs": tabs, "active_tab": active_tab}
