"""Give every journal line the property its entry carries (ADR-032 §2).

`post_journal` derived the property from the lease only after it had built the lines, so
lease-sourced lines were posted without the property dimension the blueprint requires.
The entry itself was correct; the lines are backfilled from it here. Portfolio-level
entries (owner draws, bank transfers) have no property and are left alone.
"""

from django.db import migrations

BACKFILL = """
UPDATE accounting_journalline AS line
SET property_id = entry.property_id
FROM accounting_journalentry AS entry
WHERE line.entry_id = entry.id
  AND line.property_id IS NULL
  AND entry.property_id IS NOT NULL
"""


class Migration(migrations.Migration):
    dependencies = [
        ("accounting", "0007_post_tenancy_mappings"),
    ]

    operations = [
        migrations.RunSQL(BACKFILL, reverse_sql=migrations.RunSQL.noop),
    ]
