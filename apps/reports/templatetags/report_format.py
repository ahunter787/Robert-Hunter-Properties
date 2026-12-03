"""Presenting a report cell without deciding its type in the template."""

import datetime as dt
from decimal import Decimal

from django import template

register = template.Library()


@register.filter
def report_cell(value):
    """Money, dates and plain values as a reader expects them."""
    if value is None or value == "":
        return "—"
    if isinstance(value, Decimal):
        return f"${value:,.2f}"
    if isinstance(value, (dt.date, dt.datetime)):
        return f"{value:%b} {value.day}, {value.year}"
    return value
