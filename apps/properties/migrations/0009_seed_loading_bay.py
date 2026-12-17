"""Add the commercial loading-bay building amenity."""

from django.db import migrations


def seed_loading_bay(apps, schema_editor):
    Amenity = apps.get_model("properties", "Amenity")
    Amenity.objects.get_or_create(name="Loading bay")


class Migration(migrations.Migration):
    dependencies = [("properties", "0008_property_amenities")]
    operations = [migrations.RunPython(seed_loading_bay, migrations.RunPython.noop)]
