"""The move-out home: one path from ending a tenancy to settlement (ADR-040)."""

import datetime as dt
import uuid
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.leases import services as lease_services
from apps.ledger import deposits
from apps.ledger import services as ledger_services
from apps.ledger.models import ChargeKind, PostTenancyReason
from tests.factories import make_charge, make_lease, make_manager, make_tenant

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()


def manager():
    return make_manager(username=f"move-out-manager-{uuid.uuid4().hex[:8]}")


def ended_lease(*, balance=0, deposit=0):
    lease = make_lease(
        start_date=TODAY - dt.timedelta(days=200),
        end_date=TODAY - dt.timedelta(days=20),
        deposit=Decimal(deposit),
    )
    if Decimal(deposit) > 0:
        deposits.record(
            lease,
            kind="RECEIVED",
            amount=Decimal(deposit),
            date=TODAY - dt.timedelta(days=200),
            actor=manager(),
        )
    if Decimal(balance) > 0:
        make_charge(lease, amount=Decimal(balance), due_date=TODAY - dt.timedelta(days=30))
    lease.status = "ENDED"
    lease.ended_on = TODAY
    lease.end_reason = "END_OF_TERM"
    lease.save(update_fields=["status", "ended_on", "end_reason"])
    return lease


def test_both_lease_routes_offer_the_e6_action(client):
    lease = ended_lease()
    charge = ledger_services.create_charge(
        lease,
        description="Wall repair after move-out",
        amount=Decimal("80.00"),
        due_date=TODAY,
        kind=ChargeKind.POST_TENANCY,
        post_tenancy_reason=PostTenancyReason.UNPAID_RENT,
        lease_clause="Clause 14 — damage",
        actor=manager(),
    )
    client.force_login(manager())

    for url in (
        reverse("leases:lease-detail", args=[lease.pk]) + "?section=money",
        reverse("ledger:lease-ledger", args=[lease.pk]),
    ):
        body = client.get(url).content.decode()
        assert "Raise a post-tenancy charge" in body
        assert charge.description in body

    active = make_lease()
    active_body = client.get(reverse("leases:lease-detail", args=[active.pk])).content.decode()
    assert "Raise a post-tenancy charge" not in active_body


def test_ending_a_tenancy_lands_on_move_out(client):
    lease = make_lease(
        start_date=TODAY - dt.timedelta(days=100),
        end_date=TODAY + dt.timedelta(days=100),
    )
    client.force_login(manager())

    response = client.post(
        reverse("leases:lease-end", args=[lease.pk]),
        {
            "ended_on": TODAY.isoformat(),
            "reason": "END_OF_TERM",
            "note": "Term ran out.",
            "stage": "confirm",
        },
    )

    assert response.status_code == 302
    assert response["Location"] == reverse("leases:lease-move-out", args=[lease.pk])


def test_move_out_shows_every_blocker_with_a_link(client):
    lease = ended_lease(balance=300, deposit=500)
    client.force_login(manager())

    body = client.get(reverse("leases:lease-move-out", args=[lease.pk])).content.decode()

    assert "What to do next" in body
    assert "is still owed" in body
    assert "still held" in body
    assert reverse("ledger:lease-ledger", args=[lease.pk]) in body
    assert reverse("ledger:deposit", args=[lease.pk]) in body

    settle = client.get(reverse("leases:lease-settle", args=[lease.pk])).content.decode()
    assert "not ready to settle" in settle
    assert reverse("ledger:lease-ledger", args=[lease.pk]) in settle
    assert "Settle financial account</button>" not in settle


def test_the_settle_form_appears_only_when_nothing_is_outstanding(client):
    lease = ended_lease()
    client.force_login(manager())

    body = client.get(reverse("leases:lease-settle", args=[lease.pk])).content.decode()

    assert "This account is not ready to settle" not in body
    assert "Settle financial account</button>" in body
    assert "Back to move-out" in body or "Cancel" in body


def test_settling_returns_to_move_out_and_reads_as_settled(client):
    lease = ended_lease()
    client.force_login(manager())

    response = client.post(
        reverse("leases:lease-settle", args=[lease.pk]), {"note": "Nothing owed."}
    )

    assert response.status_code == 302
    assert response["Location"] == reverse("leases:lease-move-out", args=[lease.pk])
    lease.refresh_from_db()
    assert lease.is_settled

    body = client.get(reverse("leases:lease-move-out", args=[lease.pk])).content.decode()
    assert "This account is settled" in body
    assert reverse("leases:lease-reopen", args=[lease.pk]) in body
    assert "Raise a post-tenancy charge" not in body


def test_move_out_is_only_for_an_ended_tenancy(client):
    active = make_lease()
    client.force_login(manager())

    response = client.get(reverse("leases:lease-move-out", args=[active.pk]))

    assert response.status_code == 302
    assert response["Location"] == reverse("leases:lease-detail", args=[active.pk])


def test_a_tenant_cannot_reach_move_out_or_settlement(client):
    lease = ended_lease()
    client.force_login(make_tenant())

    assert client.get(reverse("leases:lease-move-out", args=[lease.pk])).status_code == 403
    assert client.get(reverse("leases:lease-settle", args=[lease.pk])).status_code == 403


def test_the_move_out_tab_appears_only_for_ended_leases(client):
    ended = ended_lease()
    active = make_lease()
    client.force_login(manager())

    ended_body = client.get(reverse("leases:lease-detail", args=[ended.pk])).content.decode()
    active_body = client.get(reverse("leases:lease-detail", args=[active.pk])).content.decode()

    assert reverse("leases:lease-move-out", args=[ended.pk]) in ended_body
    assert reverse("leases:lease-move-out", args=[active.pk]) not in active_body


def test_evidence_upload_returns_to_the_charge_form(client):
    lease = ended_lease()
    client.force_login(manager())

    response = client.get(reverse("documents:upload") + f"?lease={lease.pk}&return=post-tenancy")

    assert response.status_code == 200
    assert response.context["back_url"] == reverse("ledger:post-tenancy-charge", args=[lease.pk])
    assert "staff-only evidence" in response.content.decode()


def test_an_unrecognised_return_is_ignored(client):
    lease = ended_lease()
    client.force_login(manager())

    response = client.get(
        reverse("documents:upload") + f"?lease={lease.pk}&return=https://example.org/"
    )

    assert response.status_code == 200
    assert "example.org" not in response.context["back_url"]


def test_the_charge_form_links_to_the_evidence_upload(client):
    lease = ended_lease()
    client.force_login(manager())

    body = client.get(reverse("ledger:post-tenancy-charge", args=[lease.pk])).content.decode()

    assert 'name="action" value="upload-evidence"' in body
    assert "Save details and upload evidence" in body


def test_a_post_tenancy_charge_returns_to_move_out(client):
    lease = ended_lease()
    client.force_login(manager())

    response = client.post(
        reverse("ledger:post-tenancy-charge", args=[lease.pk]),
        {
            "description": "Unpaid final month",
            "amount": "250.00",
            "due_date": TODAY.isoformat(),
            "post_tenancy_reason": PostTenancyReason.UNPAID_RENT,
            "lease_clause": "Clause 4 — rent",
        },
    )

    assert response.status_code == 302
    assert response["Location"] == reverse("leases:lease-move-out", args=[lease.pk])


def test_settlement_blockers_list_every_open_prerequisite():
    lease = ended_lease(balance=100, deposit=200)

    blockers = lease_services.settlement_blockers(lease)

    assert [blocker["code"] for blocker in blockers] == ["balance", "deposit"]
    assert blockers[0]["target"] == "ledger"
    assert blockers[1]["target"] == "deposit"


def test_uploading_evidence_files_it_staff_only_and_returns_to_the_charge(client):
    from apps.documents.models import Document
    from tests.documents.helpers import upload

    lease = ended_lease()
    client.force_login(manager())

    response = client.post(
        reverse("documents:upload") + f"?lease={lease.pk}&return=post-tenancy",
        {
            "title": "Wall photo",
            "category": "INSPECTION",
            "file": upload(),
            "tenant_visible": "on",
            "document_date": TODAY.isoformat(),
            "note": "",
        },
    )

    assert response.status_code == 302, response.context["form"].errors
    assert response["Location"] == reverse("ledger:post-tenancy-charge", args=[lease.pk])
    document = Document.objects.get(title="Wall photo")
    assert document.tenant_visible is False
    assert document.lease_id == lease.pk


def test_the_statement_does_not_offer_settlement_while_blocked(client):
    lease = ended_lease(balance=100)
    client.force_login(manager())

    body = client.get(reverse("ledger:move-out", args=[lease.pk])).content.decode()

    assert "Continue move-out" in body
    assert "Settle financial account</a>" not in body


@pytest.mark.django_db(transaction=True)
def test_settling_works_without_an_ambient_transaction(client):
    """select_for_update needs a real transaction; the test harness usually hides that."""
    lease = ended_lease()
    client.force_login(manager())

    response = client.post(
        reverse("leases:lease-settle", args=[lease.pk]), {"note": "Nothing owed."}
    )

    assert response.status_code == 302
    lease.refresh_from_db()
    assert lease.is_settled
