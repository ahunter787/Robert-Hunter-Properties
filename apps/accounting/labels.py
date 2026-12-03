"""Human labels for kernel identifiers (ADR-039).

The raw key stays the source of truth; these maps only decide how it reads to the office.
Support can still search by the raw key, and the raw value is always available under a
"Technical details" disclosure.
"""

SOURCE_PREFIX = {
    "charge": "Tenant charge",
    "payment": "Payment",
    "application": "Credit applied",
    "deposit": "Security deposit",
    "bill": "Vendor bill",
    "opening": "Starting balance",
    "closing": "Period close",
    "export": "Accountant export",
    "manual": "Manual entry",
    "write_off": "Write-off",
}

TRANSITION = {
    "created": "recorded",
    "recorded": "recorded",
    "cleared": "cleared",
    "reversed": "reversed",
    "voided": "voided",
    "received": "received",
    "returned": "returned",
    "withheld": "withheld",
    "applied": "applied",
    "released": "released",
    "posted": "posted",
    "closed": "closed",
    "paid": "paid",
    "imported": "imported",
}

#: One phrase per seeded mapping, so the chart never has to explain a dotted key.
MAPPING_LABELS = {
    "charge.RENT": "Monthly rent",
    "charge.NNN": "Triple-net (NNN) charges",
    "charge.UTILITY": "Utility recoveries",
    "charge.MAINTENANCE": "Maintenance recoveries",
    "charge.OTHER": "Other tenant charges",
    "charge.MANUAL": "Manually entered charge",
    "charge.POST_TENANCY.DAMAGE": "Post-tenancy damage",
    "charge.POST_TENANCY.CLEANING": "Post-tenancy cleaning",
    "charge.POST_TENANCY.UNPAID_RENT": "Post-tenancy unpaid rent",
    "charge.POST_TENANCY.NSF": "Returned-payment (NSF) fee",
    "charge.POST_TENANCY.EARLY_TERMINATION": "Early-termination fee",
    "charge.POST_TENANCY.OTHER": "Other post-tenancy charge",
    "charge.DEFAULT": "Default income account",
    "write_off": "Bad-debt write-off",
}


def source_label(source_key: str) -> str:
    """``charge:20:created`` → ``Tenant charge #20 — recorded``."""
    parts = (source_key or "").split(":")
    if len(parts) >= 3 and parts[1].isdigit():
        prefix = SOURCE_PREFIX.get(parts[0], parts[0].replace("_", " ").capitalize())
        transition = TRANSITION.get(parts[2], parts[2].replace("_", " "))
        return f"{prefix} #{parts[1]} — {transition}"
    return (source_key or "").replace(":", " ")


def event_label(event_type: str) -> str:
    return TRANSITION.get(event_type, (event_type or "").replace("_", " "))


def mapping_label(event_key: str) -> str:
    if event_key in MAPPING_LABELS:
        return MAPPING_LABELS[event_key]
    return (event_key or "").replace(".", " · ").replace("_", " ").capitalize()
