"""Ended tenancies can leave the working list without losing their history."""

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.leases.models import Lease, LeaseAccountStatus, LeaseStatus
from apps.leases.services import archive_lease
from tests.factories import make_lease, make_manager, make_unit

pytestmark = pytest.mark.django_db


def settled_ended_lease():
    lease = make_lease(make_unit(identifier="Archive A", square_feet=900))
    lease.status = LeaseStatus.ENDED
    lease.ended_on = lease.start_date
    lease.account_status = LeaseAccountStatus.SETTLED
    lease.settled_at = timezone.now()
    lease.save()
    return lease


def test_archive_hides_the_tenancy_from_the_default_list(client):
    lease = settled_ended_lease()
    manager = make_manager(username="archive-manager")
    client.force_login(manager)

    response = client.post(reverse("leases:lease-archive", args=[lease.pk]))
    assert response.status_code == 302
    lease.refresh_from_db()
    assert lease.is_archived is True

    default = client.get(reverse("leases:lease-list"))
    assert lease not in list(default.context["leases"])
    archived = client.get(reverse("leases:lease-list") + "?archived=1")
    assert lease in list(archived.context["leases"])


def test_archive_requires_a_settled_ended_tenancy():
    lease = make_lease(make_unit(identifier="Open account", square_feet=900))
    lease.status = LeaseStatus.ENDED
    lease.ended_on = lease.start_date
    lease.save()

    with pytest.raises(ValidationError, match="Settle"):
        archive_lease(lease)


def test_a_tenancy_can_be_restored_from_the_archive(client):
    lease = settled_ended_lease()
    archive_lease(lease)
    client.force_login(make_manager(username="restore-manager"))

    response = client.post(reverse("leases:lease-restore", args=[lease.pk]))
    assert response.status_code == 302
    lease.refresh_from_db()
    assert lease.is_archived is False
    assert Lease.objects.filter(pk=lease.pk, is_archived=False).exists()


def test_rent_and_payments_hides_archived_by_default(client):
    from apps.ledger.services import ledger_rows

    lease = settled_ended_lease()
    archive_lease(lease)
    assert lease not in [row.lease for row in ledger_rows()]
    assert lease in [row.lease for row in ledger_rows(include_archived=True)]

    client.force_login(make_manager(username="ledger-archive-manager"))
    body = client.get(reverse("ledger:overview")).content.decode()
    assert lease.unit.identifier not in body
    archived = client.get(reverse("ledger:overview") + "?archived=1").content.decode()
    assert lease.unit.identifier in archived
