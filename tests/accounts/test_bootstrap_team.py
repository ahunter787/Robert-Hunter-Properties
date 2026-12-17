"""The clean-database team bootstrap creates only the two team accounts."""

import pytest
from django.core.management import CommandError, call_command

from apps.accounts.models import Role, User
from tests.factories import make_property

pytestmark = pytest.mark.django_db


def test_bootstrap_creates_robert_and_austin_only():
    call_command(
        "bootstrap_team",
        owner_email="robert@example.test",
        austin_email="austin@example.test",
        owner_password="owner-pass",
        austin_password="consultant-pass",
    )

    robert = User.objects.get(username="robert")
    austin = User.objects.get(username="austin")
    assert robert.role == Role.SUPERADMIN
    assert robert.is_owner is True
    assert robert.is_team_member is True
    assert robert.check_password("owner-pass")
    assert austin.role == Role.MANAGER
    assert austin.is_owner is False
    assert austin.is_team_member is True
    assert austin.check_password("consultant-pass")
    assert not User.objects.exclude(username__in=["robert", "austin"]).exists()


def test_bootstrap_refuses_to_overwrite():
    call_command(
        "bootstrap_team",
        owner_email="robert@example.test",
        austin_email="austin@example.test",
        owner_password="owner-pass",
        austin_password="consultant-pass",
    )
    with pytest.raises(CommandError, match="already exists"):
        call_command(
            "bootstrap_team",
            owner_email="other@example.test",
            austin_email="other@example.test",
            owner_password="x",
            austin_password="x",
        )


def test_bootstrap_does_not_touch_portfolio_data():
    make_property(name="Existing property")
    call_command(
        "bootstrap_team",
        owner_email="robert@example.test",
        austin_email="austin@example.test",
        owner_password="owner-pass",
        austin_password="consultant-pass",
    )
    from apps.properties.models import Property

    assert Property.objects.filter(name="Existing property").exists()


def test_invitation_delivery_failure_is_reported_not_fatal(monkeypatch):
    from apps.accounts import emails
    from apps.accounts.models import User

    user = User.objects.create_user(username="invite-failure", email="invite@example.test")
    monkeypatch.setattr(
        emails, "send_mail", lambda *args, **kwargs: (_ for _ in ()).throw(OSError("mail down"))
    )
    assert emails.send_invitation(user, "http://127.0.0.1:8001/") is False
