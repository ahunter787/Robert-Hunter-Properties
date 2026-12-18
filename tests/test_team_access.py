"""Robert and Austin share the staff capability set; only the Owner flag differs."""

import pytest
from django.urls import reverse

from apps.accounts.models import Role
from tests.factories import make_manager, make_property, make_superadmin

pytestmark = pytest.mark.django_db


def test_a_team_manager_reaches_operating_business_surfaces(client):
    manager = make_manager(username="team-consultant", is_team_member=True)
    make_property()
    client.force_login(manager)

    assert client.get(reverse("manage:home")).status_code == 200
    assert client.get(reverse("accounting:overview")).status_code == 200
    assert client.get(reverse("accounting:overview") + "?section=close").status_code == 403
    assert client.get(reverse("banking:index")).status_code == 200
    assert client.get(reverse("accounting:bank-create")).status_code == 403
    reports = client.get(reverse("reports:index")).content.decode()
    assert "Property operations" in reports
    assert "Financial statements" not in reports


def test_a_non_team_manager_keeps_the_old_boundary(client):
    manager = make_manager(username="ordinary-manager")
    client.force_login(manager)
    assert client.get(reverse("accounting:overview")).status_code == 200
    assert client.get(reverse("accounting:overview") + "?section=close").status_code == 403
    assert client.get(reverse("banking:index")).status_code == 200
    assert client.get(reverse("accounting:bank-create")).status_code == 403
    assert client.get(reverse("manage:finances"), follow=True).status_code == 200


def test_owner_flag_is_visible_and_team_label_is_shared(client):
    owner = make_superadmin(username="owner-flag", is_owner=True, is_team_member=True)
    client.force_login(owner)
    body = client.get(reverse("manage:home")).content.decode()
    assert "Owner" in body

    consultant = make_manager(username="consultant-flag", is_team_member=True)
    client.force_login(consultant)
    body = client.get(reverse("manage:home")).content.decode()
    assert "Team" in body


def test_a_team_manager_cannot_change_their_own_role(client):
    manager = make_manager(username="team-manager-self", is_team_member=True)
    client.force_login(manager)

    response = client.post(
        reverse("manage:account-role", args=[manager.pk]), {"role": Role.SUPERADMIN}
    )

    assert response.status_code == 403
    manager.refresh_from_db()
    assert manager.role == Role.MANAGER


def test_a_team_manager_cannot_change_another_accounts_role(client):
    manager = make_manager(username="team-manager-other", is_team_member=True)
    target = make_manager(username="team-role-target")
    client.force_login(manager)

    response = client.post(reverse("manage:account-role", args=[target.pk]), {"role": Role.ADMIN})

    assert response.status_code == 403
    target.refresh_from_db()
    assert target.role == Role.MANAGER


def test_a_team_manager_does_not_see_the_role_editor(client):
    manager = make_manager(username="team-manager-viewer", is_team_member=True)
    target = make_manager(username="team-role-view")
    client.force_login(manager)

    response = client.get(reverse("manage:account-detail", args=[target.pk]), {"section": "access"})

    assert response.status_code == 200
    assert "Change role" not in response.content.decode()
