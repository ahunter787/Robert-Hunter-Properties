"""Seed the shared team capability and Robert's Owner flag.

The current application has the owner superadmin and Austin's manager account. Both are one team; the
Owner flag is communication only. Future accounts need an explicit team flag rather than inheriting it
from a role.
"""

from django.db import migrations


def forwards(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    User.objects.filter(role="SUPERADMIN").update(is_owner=True, is_team_member=True)
    User.objects.filter(role="MANAGER").update(is_team_member=True)


def backwards(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    User.objects.update(is_owner=False, is_team_member=False)


class Migration(migrations.Migration):
    dependencies = [("accounts", "0008_user_is_owner_user_is_team_member_and_more")]
    operations = [migrations.RunPython(forwards, backwards)]
