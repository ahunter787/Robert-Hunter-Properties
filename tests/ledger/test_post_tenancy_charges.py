"""Post-tenancy charges carry their just cause (E6, P4-E6).

A remedial charge — damage, cleaning, unpaid rent, a returned payment, an early-termination
fee — may be raised after a tenancy ends. It is the one relaxation of "only a running tenancy
takes obligations": the charge carries a reason code, the lease clause it rests on and the
staff-only evidence filed against the tenancy, and a settled account still takes nothing.
"""

from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.audit.models import AuditAction, AuditEvent
from apps.ledger import services
from apps.ledger.models import Charge, ChargeEvidence, ChargeKind, PostTenancyReason
from tests.documents.helpers import make_document
from tests.factories import make_lease, make_manager

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()
AMOUNT = Decimal("250.00")


def an_ended_lease(**fields):
    lease = make_lease(**fields)
    lease.status = "ENDED"
    lease.ended_on = TODAY
    lease.end_reason = "END_OF_TERM"
    lease.save(update_fields=["status", "ended_on", "end_reason"])
    return lease


def raise_charge(lease, **fields):
    fields.setdefault("description", "Wall repair")
    fields.setdefault("amount", AMOUNT)
    fields.setdefault("due_date", TODAY)
    fields.setdefault("kind", ChargeKind.POST_TENANCY)
    fields.setdefault("post_tenancy_reason", PostTenancyReason.DAMAGE)
    fields.setdefault("lease_clause", "Clause 14 — damage to the premises")
    return services.create_charge(lease, **fields)


def a_damage_charge(lease=None):
    lease = lease or an_ended_lease()
    return raise_charge(lease, evidence=(make_document(lease=lease, title="Wall photo"),))


def test_a_damage_charge_is_raised_with_its_clause_and_evidence():
    lease = an_ended_lease()
    document = make_document(lease=lease, title="Wall photo")

    charge = raise_charge(lease, evidence=(document,))

    assert charge.kind == ChargeKind.POST_TENANCY
    assert charge.post_tenancy_reason == PostTenancyReason.DAMAGE
    assert charge.lease_clause.startswith("Clause 14")
    assert list(charge.evidence.values_list("document_id", flat=True)) == [document.pk]
    assert AuditEvent.objects.filter(
        action=AuditAction.CHARGE_CREATED, object_id=str(charge.pk)
    ).exists()


def test_unpaid_rent_needs_no_attachment():
    lease = an_ended_lease()

    charge = raise_charge(
        lease,
        post_tenancy_reason=PostTenancyReason.UNPAID_RENT,
        description="October rent",
        lease_clause="Clause 3 — rent",
    )

    assert charge.evidence.count() == 0


def test_a_running_tenancy_cannot_raise_a_post_tenancy_charge():
    lease = make_lease()

    with pytest.raises(ValidationError):
        raise_charge(lease, evidence=(make_document(lease=lease),))


def test_a_settled_account_takes_nothing():
    lease = an_ended_lease()
    lease.account_status = "SETTLED"
    lease.settled_at = timezone.now()
    lease.save(update_fields=["account_status", "settled_at"])

    with pytest.raises(ValidationError):
        raise_charge(lease, evidence=(make_document(lease=lease),))


def test_the_reason_code_is_required():
    lease = an_ended_lease()

    with pytest.raises(ValidationError):
        raise_charge(lease, post_tenancy_reason="", evidence=(make_document(lease=lease),))


def test_the_lease_clause_is_required():
    lease = an_ended_lease()

    with pytest.raises(ValidationError):
        raise_charge(lease, lease_clause="  ", evidence=(make_document(lease=lease),))


def test_evidence_is_required_unless_the_charge_is_unpaid_rent():
    lease = an_ended_lease()

    with pytest.raises(ValidationError):
        raise_charge(lease, evidence=())


def test_evidence_must_belong_to_this_tenancy():
    lease = an_ended_lease()
    other = an_ended_lease()

    with pytest.raises(ValidationError):
        raise_charge(lease, evidence=(make_document(lease=other),))


def test_tenant_visible_evidence_is_refused():
    lease = an_ended_lease()

    with pytest.raises(ValidationError):
        raise_charge(lease, evidence=(make_document(lease=lease, tenant_visible=True),))


def test_only_a_post_tenancy_charge_carries_a_cause():
    lease = make_lease()

    with pytest.raises(ValidationError):
        services.create_charge(
            lease,
            description="Key",
            amount=Decimal("25.00"),
            due_date=TODAY,
            kind=ChargeKind.MANUAL,
            post_tenancy_reason=PostTenancyReason.DAMAGE,
        )


def test_charge_evidence_is_append_only():
    charge = a_damage_charge()

    with pytest.raises(ValidationError):
        charge.evidence.first().delete()

    with pytest.raises(ValidationError):
        ChargeEvidence.objects.create(charge=charge, document=charge.evidence.first().document)


def test_a_post_tenancy_charge_is_frozen_once_written():
    charge = a_damage_charge()

    charge.lease_clause = "A different clause"
    with pytest.raises(ValidationError):
        charge.save()


def test_the_screen_raises_the_charge(client):
    lease = an_ended_lease()
    document = make_document(lease=lease)
    client.force_login(make_manager())

    response = client.post(
        reverse("ledger:post-tenancy-charge", args=[lease.pk]),
        {
            "description": "Cleaning after move-out",
            "amount": "180.00",
            "due_date": TODAY.isoformat(),
            "post_tenancy_reason": PostTenancyReason.CLEANING,
            "lease_clause": "Clause 14 — cleaning",
            "evidence": [document.pk],
        },
    )

    assert response.status_code == 302
    charge = Charge.objects.get(lease=lease, description="Cleaning after move-out")
    assert charge.post_tenancy_reason == PostTenancyReason.CLEANING
    assert charge.evidence.count() == 1


def test_the_screen_reports_a_refusal_on_a_running_tenancy(client):
    lease = make_lease()
    document = make_document(lease=lease)
    client.force_login(make_manager())

    response = client.post(
        reverse("ledger:post-tenancy-charge", args=[lease.pk]),
        {
            "description": "Damage",
            "amount": "180.00",
            "due_date": TODAY.isoformat(),
            "post_tenancy_reason": PostTenancyReason.DAMAGE,
            "lease_clause": "Clause 14",
            "evidence": [document.pk],
        },
    )

    assert response.status_code == 200
    assert not Charge.objects.filter(lease=lease, kind=ChargeKind.POST_TENANCY).exists()


def test_the_screen_renders_for_an_ended_tenancy(client):
    lease = an_ended_lease()
    client.force_login(make_manager())

    response = client.get(reverse("ledger:post-tenancy-charge", args=[lease.pk]))

    assert response.status_code == 200
    body = response.content.decode()
    assert "post_tenancy_reason" in body
    assert "lease_clause" in body


def test_the_ledger_lists_the_charge_with_its_evidence(client):
    lease = an_ended_lease()
    document = make_document(lease=lease, title="Wall photo")
    raise_charge(lease, evidence=(document,))
    client.force_login(make_manager())

    response = client.get(reverse("ledger:lease-ledger", args=[lease.pk]))

    assert response.status_code == 200
    body = response.content.decode()
    assert "Post-tenancy charges" in body
    assert "Wall photo" in body
    assert "Clause 14" in body
