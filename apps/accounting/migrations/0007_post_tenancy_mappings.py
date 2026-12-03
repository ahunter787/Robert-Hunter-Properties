"""Map post-tenancy charge reasons to their income accounts (E6).

The reason code is the just cause of the charge and also picks the account: damage and
cleaning are recovery income, unpaid rent stays rent, and the rest are other income.
"""

from django.db import migrations

MAPPINGS = [
    ("charge.POST_TENANCY.DAMAGE", "4350"),
    ("charge.POST_TENANCY.CLEANING", "4350"),
    ("charge.POST_TENANCY.UNPAID_RENT", "4000"),
    ("charge.POST_TENANCY.NSF", "4900"),
    ("charge.POST_TENANCY.EARLY_TERMINATION", "4900"),
    ("charge.POST_TENANCY.OTHER", "4900"),
]


def add_mappings(apps, schema_editor):
    ChartAccount = apps.get_model("accounting", "ChartAccount")
    AccountMapping = apps.get_model("accounting", "AccountMapping")
    for event_key, code in MAPPINGS:
        account = ChartAccount.objects.filter(code=code).first()
        if account is None:
            continue
        AccountMapping.objects.update_or_create(event_key=event_key, defaults={"account": account})


def remove_mappings(apps, schema_editor):
    AccountMapping = apps.get_model("accounting", "AccountMapping")
    AccountMapping.objects.filter(event_key__in=[key for key, _ in MAPPINGS]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("accounting", "0006_b5_exports_owner"),
    ]

    operations = [
        migrations.RunPython(add_mappings, remove_mappings),
    ]
