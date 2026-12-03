"""Give every seeded account mapping a readable description.

The chart used to print the raw event key (``charge.POST_TENANCY.UNPAID_RENT``). With a
description the office reads "Post-tenancy unpaid rent"; the key stays available under
Technical details (ADR-039).
"""

from django.db import migrations

LABELS = {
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


def forwards(apps, schema_editor):
    AccountMapping = apps.get_model("accounting", "AccountMapping")
    for event_key, label in LABELS.items():
        AccountMapping.objects.filter(event_key=event_key, description="").update(
            description=label
        )


def backwards(apps, schema_editor):
    AccountMapping = apps.get_model("accounting", "AccountMapping")
    AccountMapping.objects.filter(description__in=list(LABELS.values())).update(
        description=""
    )


class Migration(migrations.Migration):
    dependencies = [("accounting", "0008_backfill_line_property")]
    operations = [migrations.RunPython(forwards, backwards)]
