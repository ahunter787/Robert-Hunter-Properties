"""The accounting workspace: one shell, sections that switch in place, and its action."""

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.accounting import services, workspace
from apps.accounting.models import JournalEntry
from apps.audit.models import AuditEvent
from tests.factories import (
    make_admin,
    make_charge,
    make_lease,
    make_manager,
    make_tenant,
)

pytestmark = pytest.mark.django_db


def a_manager_client(client):
    client.force_login(make_manager())
    return client


def test_every_section_renders_the_same_shell(client):
    a_manager_client(client)

    for key, _label in workspace.SECTIONS:
        response = client.get(reverse("accounting:overview") + f"?section={key}")
        body = response.content.decode()
        assert response.status_code == 200, key
        assert 'aria-label="Accounting sections"' in body, key
        tabs = body[
            body.index('aria-label="Accounting sections"') : body.index(
                "</nav>", body.index('aria-label="Accounting sections"')
            )
        ]
        assert tabs.count('aria-current="page"') == 1, key
        assert f'href="?section={key}" aria-current="page"' in tabs, key


def test_an_unknown_section_falls_back_to_the_overview(client):
    a_manager_client(client)

    response = client.get(reverse("accounting:overview") + "?section=nonsense")

    assert response.status_code == 302
    assert response.url.endswith("?section=overview")


def test_old_section_urls_redirect_and_keep_their_query(client):
    a_manager_client(client)

    response = client.get(reverse("accounting:journal-list") + "?page=2&q=rent")

    assert response.status_code == 302
    assert response.url.startswith(reverse("accounting:overview") + "?")
    assert "section=journal" in response.url
    assert "page=2" in response.url
    assert "q=rent" in response.url


@pytest.mark.parametrize(
    "name,section",
    [
        ("accounting:chart", "accounts"),
        ("accounting:control", "book-checks"),
        ("accounting:opening-list", "starting-balances"),
        ("accounting:bill-list", "vendor-bills"),
        ("accounting:bank-list", "banking"),
        ("accounting:owner-list", "owner-money"),
        ("accounting:closing", "period-close"),
        ("accounting:export-index", "accountant-exports"),
    ],
)
def test_each_old_url_points_at_its_section(client, name, section):
    a_manager_client(client)

    response = client.get(reverse(name))

    assert response.status_code == 302
    assert f"section={section}" in response.url


def test_a_tenant_cannot_reach_the_workspace_or_an_old_url(client):
    client.force_login(make_tenant())

    assert client.get(reverse("accounting:overview")).status_code == 403
    assert client.get(reverse("accounting:journal-list")).status_code == 403


def test_the_journal_shows_human_labels_and_no_raw_key(client):
    lease = make_lease()
    charge = make_charge(lease, amount=Decimal("100.00"))
    services.sync_pending()
    a_manager_client(client)

    body = client.get(reverse("accounting:overview") + "?section=journal").content.decode()

    assert f"Tenant charge #{charge.pk}" in body
    assert "charge:" not in body


def test_a_journal_detail_keeps_the_raw_key_behind_a_disclosure(client):
    lease = make_lease()
    charge = make_charge(lease, amount=Decimal("100.00"))
    services.sync_pending()
    a_manager_client(client)
    entry = JournalEntry.objects.get(source_key=f"charge:{charge.pk}:created")

    body = client.get(reverse("accounting:journal-detail", args=[entry.pk])).content.decode()

    assert "Technical details" in body
    assert body.index(f"charge:{charge.pk}:created") > body.index("Technical details")


def test_the_chart_shows_what_each_mapping_is_for(client):
    a_manager_client(client)

    body = client.get(reverse("accounting:overview") + "?section=accounts").content.decode()

    assert "Monthly rent" in body
    assert body.index("charge.RENT") > body.index("Technical mapping keys")


def test_pending_entries_are_posted_by_an_admin_and_audited(client):
    lease = make_lease()
    charge = make_charge(lease, amount=Decimal("100.00"))
    assert not JournalEntry.objects.filter(source_key=f"charge:{charge.pk}:created").exists()
    client.force_login(make_admin())

    response = client.post(reverse("accounting:overview") + "?section=book-checks")

    assert response.status_code == 302
    assert response.url.endswith("?section=book-checks")
    assert JournalEntry.objects.filter(source_key=f"charge:{charge.pk}:created").exists()
    assert AuditEvent.objects.filter(action="ACCOUNTING_SYNC_RUN").exists()
    # A second post changes nothing.
    before = JournalEntry.objects.count()
    client.post(reverse("accounting:overview") + "?section=book-checks")
    assert JournalEntry.objects.count() == before


def test_a_manager_may_read_book_checks_but_not_post(client):
    make_charge(make_lease(), amount=Decimal("100.00"))
    client.force_login(make_manager())

    read = client.get(reverse("accounting:overview") + "?section=book-checks")
    post = client.post(reverse("accounting:overview") + "?section=book-checks")

    assert read.status_code == 200
    assert b"An administrator can post these from this page." in read.content
    assert post.status_code == 403


def test_a_tenant_cannot_post_pending_entries(client):
    client.force_login(make_tenant())
    assert client.post(reverse("accounting:overview") + "?section=book-checks").status_code == 403
