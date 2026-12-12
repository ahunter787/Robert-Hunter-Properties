"""The owner's stored landing preference.

Robert answered that the Business overview replaces the current dashboard as his
home, while the landing page must be an explicit account preference rather than a
SUPERADMIN rule. This gives existing superadmin accounts that preference once; new
staff accounts start on Operations until someone chooses otherwise.
"""

from django.db import migrations


def forwards(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    User.objects.filter(role="SUPERADMIN").update(landing_workspace="BUSINESS")


def backwards(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    User.objects.filter(landing_workspace="BUSINESS").update(landing_workspace="OPERATIONS")


class Migration(migrations.Migration):
    dependencies = [("accounts", "0006_user_landing_workspace")]
    operations = [migrations.RunPython(forwards, backwards)]
