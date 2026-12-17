"""The accounting workspace: six sections, Tools, and its safeguards."""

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

TODAY = __import__("django.utils.timezone", fromlist=["timezone"]).localdate()


def signed_in(client, user):
    client.force_login(user)
    return client


def test_every_section_renders_the_same_shell(client):
    signed_in(client, make_admin())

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
        if key in workspace.TOOL_SECTION_KEYS:
            assert 'aria-label="Accounting tools"' in body, key
        else:
            assert tabs.count('aria-current="page"') == 1, key


def test_tool_pages_mark_the_tools_tab(client):
    signed_in(client, make_admin())
    body = client.get(reverse("accounting:overview") + "?section=opening").content.decode()

    assert 'aria-label="Accounting tools"' in body
    assert 'href="?section=opening" aria-current="page"' in body


def test_an_unknown_section_falls_back_to_the_overview(client):
    signed_in(client, make_admin())

    response = client.get(reverse("accounting:overview") + "?section=nonsense")

    assert response.status_code == 302
    assert response.url.endswith("?section=income-expenses")


@pytest.mark.parametrize(
    "alias,section",
    [
        ("journal", "journals"),
        ("overview", "income-expenses"),
        ("accounts", "chart"),
        ("book-checks", "close"),
        ("starting-balances", "opening"),
        ("accountant-exports", "exports"),
        ("owner-money", "owner-equity"),
        ("period-close", "close"),
    ],
)
def test_old_section_names_redirect(client, alias, section):
    signed_in(client, make_admin())

    response = client.get(reverse("accounting:overview") + f"?section={alias}")

    assert response.status_code == 302
    assert f"section={section}" in response.url


@pytest.mark.parametrize(
    "name,section",
    [
        ("accounting:chart", "chart"),
        ("accounting:control", "close"),
        ("accounting:opening-list", "opening"),
        ("accounting:bill-list", "income-expenses"),
        ("accounting:bank-list", "banking"),
        ("accounting:owner-list", "owner-equity"),
        ("accounting:closing", "close"),
        ("accounting:export-index", "exports"),
    ],
)
def test_each_old_url_points_at_its_section(client, name, section):
    signed_in(client, make_admin())

    response = client.get(reverse(name))

    assert response.status_code == 302
    assert f"section={section}" in response.url


def test_old_urls_keep_their_query(client):
    signed_in(client, make_admin())

    response = client.get(reverse("accounting:journal-list") + "?page=2&q=rent")

    assert response.status_code == 302
    assert "section=journals" in response.url
    assert "page=2" in response.url
    assert "q=rent" in response.url


def test_a_tenant_cannot_reach_the_workspace(client):
    signed_in(client, make_tenant())

    assert client.get(reverse("accounting:overview")).status_code == 403
    assert client.get(reverse("accounting:journal-list")).status_code == 403


def test_the_transactions_screen_uses_business_language(client):
    lease = make_lease()
    charge = make_charge(lease, amount=Decimal("100.00"))
    services.sync_pending()
    signed_in(client, make_admin())

    body = client.get(reverse("accounting:overview") + "?section=journals").content.decode()

    assert f"Tenant charge #{charge.pk}" in body
    assert "charge:" not in body
    assert "Journal entries" in body


def test_a_journal_detail_keeps_the_raw_key_behind_a_disclosure(client):
    lease = make_lease()
    charge = make_charge(lease, amount=Decimal("100.00"))
    services.sync_pending()
    signed_in(client, make_admin())
    entry = JournalEntry.objects.get(source_key=f"charge:{charge.pk}:created")

    body = client.get(reverse("accounting:journal-detail", args=[entry.pk])).content.decode()

    assert "Technical details" in body
    assert body.index(f"charge:{charge.pk}:created") > body.index("Technical details")


def test_the_chart_shows_what_each_mapping_is_for(client):
    signed_in(client, make_admin())

    body = client.get(reverse("accounting:overview") + "?section=chart").content.decode()

    assert "Monthly rent" in body
    assert body.index("charge.RENT") > body.index("Technical mapping keys")


def test_a_chart_account_page_shows_its_balance(client):
    lease = make_lease()
    make_charge(lease, amount=Decimal("100.00"))
    services.sync_pending()
    signed_in(client, make_admin())

    body = client.get(reverse("accounting:chart-account", args=["4000"])).content.decode()

    assert "Rent income" in body
    assert "$100.00" in body


def test_the_trial_balance_is_net_and_balances(client):
    lease = make_lease()
    make_charge(lease, amount=Decimal("100.00"))
    services.sync_pending()
    signed_in(client, make_admin())

    rows = services.trial_balance()
    by_code = {row["account"].code: row for row in rows}
    assert by_code["1200"]["debit"] == services.account_balance("1200")
    assert by_code["4000"]["credit"] == services.account_balance("4000")
    assert sum(row["debit"] for row in rows) == sum(row["credit"] for row in rows)
    assert client.get(reverse("accounting:report-trial-balance")).status_code == 200


def test_the_overview_answers_money_questions(client):
    lease = make_lease()
    make_charge(lease, amount=Decimal("100.00"))
    services.sync_pending()
    signed_in(client, make_admin())

    snapshot = services.overview_snapshot()
    assert snapshot["receivables"]["gross"]["control"] == Decimal("100.00")
    assert snapshot["receivables"]["difference"] == Decimal("0.00")
    body = client.get(reverse("accounting:overview")).content.decode()
    assert "Vendor bills" in body
    assert "Unpaid" in body


def test_the_tenant_ledger_check_separates_gross_receivables_and_credits(client):
    lease = make_lease()
    make_charge(lease, amount=Decimal("100.00"))
    services.sync_pending()
    signed_in(client, make_admin())

    tie = services.receivables_snapshot()

    assert tie["gross"]["control"] == Decimal("100.00")
    assert tie["gross"]["subledger"] == Decimal("100.00")
    assert tie["credits"]["control"] == Decimal("0.00")
    assert tie["credits"]["subledger"] == Decimal("0.00")
    assert tie["difference"] == Decimal("0.00")


def test_pending_entries_are_classified_and_posted_by_an_admin(client):
    lease = make_lease()
    charge = make_charge(lease, amount=Decimal("100.00"))
    summary = services.pending_summary()
    assert [item["key"] for item in summary["postable"]] == [f"charge:{charge.pk}:created"]
    signed_in(client, make_admin())

    response = client.post(
        reverse("accounting:overview") + "?section=close",
        {"action": "post-pending"},
    )

    assert response.status_code == 302
    assert JournalEntry.objects.filter(source_key=f"charge:{charge.pk}:created").exists()
    assert AuditEvent.objects.filter(action="ACCOUNTING_SYNC_RUN").exists()
    before = JournalEntry.objects.count()
    client.post(reverse("accounting:overview") + "?section=bookkeeping", {"action": "post-pending"})
    assert JournalEntry.objects.count() == before


def test_a_receipt_credit_is_not_counted_as_pending(client):
    """A receipt-sourced credit application never posts; it must not look like a backlog."""
    lease = make_lease()
    make_charge(lease, amount=Decimal("500.00"))
    from apps.ledger.services import record_payment

    record_payment(
        lease,
        amount=Decimal("500.00"),
        payment_date=TODAY,
        method="ACH",
        actor=make_manager(),
    )

    summary = services.pending_summary()

    assert summary["counts"]["applications"] == 0
    assert any(
        item["reason"] == "A credit from a receipt is already in receivables."
        for item in summary["not_needed"]
    )


def test_posting_a_missing_charge_can_resolve_a_difference(client):
    lease = make_lease()
    make_charge(lease, amount=Decimal("100.00"))

    assert services.receivables_snapshot()["difference"] == Decimal("-100.00")
    services.sync_pending()
    assert services.receivables_snapshot()["difference"] == Decimal("0.00")


def test_events_before_the_last_close_are_blocked_not_posted(client):
    lease = make_lease()
    make_charge(lease, amount=Decimal("100.00"))
    services.sync_pending()
    services.close_income_and_expense(as_of=TODAY, actor=make_manager())
    late = make_charge(make_lease(), amount=Decimal("50.00"))

    summary = services.pending_summary()
    assert [item["key"] for item in summary["blocked"]] == [f"charge:{late.pk}:created"]

    counts = services.sync_pending()
    assert counts["posted"] == 0
    assert counts["blocked"] == 1
    assert not JournalEntry.objects.filter(source_key=f"charge:{late.pk}:created").exists()


def test_a_manager_reads_income_expenses_but_not_company_bookkeeping(client):
    make_charge(make_lease(), amount=Decimal("100.00"))
    signed_in(client, make_manager())

    assert client.get(reverse("accounting:overview")).status_code == 200
    assert client.get(reverse("accounting:overview") + "?section=close").status_code == 403


def test_an_admin_reads_bookkeeping_and_may_post_or_close(client):
    make_charge(make_lease(), amount=Decimal("100.00"))
    signed_in(client, make_admin())

    read = client.get(reverse("accounting:overview") + "?section=close")
    post = client.post(
        reverse("accounting:overview") + "?section=close",
        {"action": "post-pending"},
    )
    close = client.post(
        reverse("accounting:overview") + "?section=close",
        {"action": "close"},
    )

    assert read.status_code == 200
    assert post.status_code in (200, 302)
    assert close.status_code in (200, 302)


def test_owner_equity_is_restricted_to_administrators(client):
    signed_in(client, make_manager())
    assert client.get(reverse("accounting:overview") + "?section=owner-equity").status_code == 403

    signed_in(client, make_admin())
    assert client.get(reverse("accounting:overview") + "?section=owner-equity").status_code == 200


def test_opening_balances_are_posted_by_an_administrator_only(client):
    from tests.factories import make_property

    make_property()
    signed_in(client, make_manager(username="opening-manager"))
    assert client.get(reverse("accounting:opening-create")).status_code == 403
    signed_in(client, make_admin(username="opening-admin"))
    assert client.get(reverse("accounting:opening-create")).status_code == 200


def test_an_administrator_closes_the_period_from_bookkeeping(client):
    lease = make_lease()
    make_charge(lease, amount=Decimal("100.00"))
    services.sync_pending()
    signed_in(client, make_admin())

    response = client.post(
        reverse("accounting:overview") + "?section=close",
        {"action": "close", "as_of": TODAY.isoformat()},
    )

    assert response.status_code == 302
    assert JournalEntry.objects.filter(event_type="closing").exists()


def test_a_duplicate_key_is_already_posted_not_an_error(monkeypatch):
    from django.db import IntegrityError

    from apps.accounting import services as accounting_services

    make_charge(make_lease(), amount=Decimal("100.00"))
    monkeypatch.setattr(
        accounting_services,
        "post_charge",
        lambda charge: (_ for _ in ()).throw(IntegrityError("duplicate")),
    )

    counts = accounting_services.sync_pending()

    assert counts["posted"] == 0
    assert counts["already"] == 1


def test_a_failing_entry_is_reported_without_aborting_the_rest():
    from apps.accounting.models import AccountMapping, ChartAccount

    make_charge(make_lease(), amount=Decimal("100.00"))
    mapping = AccountMapping.objects.get(event_key="charge.RENT")
    ChartAccount.objects.filter(pk=mapping.account_id).update(is_active=False)

    counts = services.sync_pending()

    assert counts["posted"] == 0
    assert len(counts["failed"]) == 1
    assert counts["failed"][0]["key"].startswith("charge:")
    assert counts["failed"][0]["reason"]


def test_the_trial_balance_report_downloads_the_same_figures(client):
    lease = make_lease()
    make_charge(lease, amount=Decimal("100.00"))
    services.sync_pending()
    signed_in(client, make_admin())

    response = client.get(reverse("accounting:report-trial-balance") + "?format=csv")

    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/csv")
    lines = response.content.decode().strip().splitlines()
    assert lines[0] == "as_of,code,account,debit,credit"
    assert any(
        line.startswith(f"{TODAY},1200,Tenant accounts receivable,100.00,0.00") for line in lines
    )
