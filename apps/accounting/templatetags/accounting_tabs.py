"""The accounting section strip, usable from the workspace and from drill-down pages."""

from django import template

from apps.accounting.workspace import SECTIONS

register = template.Library()


@register.inclusion_tag("management/partials/accounting/_tabs_links.html")
def accounting_tabs(active_section):
    return {"sections": SECTIONS, "section": active_section}
