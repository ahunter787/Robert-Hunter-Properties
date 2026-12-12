"""Maintenance and conversations stay in the property/tenancy context."""

import pytest
from django.urls import reverse

from apps.maintenance import services as maintenance_services
from tests.factories import make_lease, make_manager, make_property, make_tenant, make_unit

pytestmark = pytest.mark.django_db


def test_maintenance_queue_opens_the_contextual_request(client):
    manager = make_manager(username="maint-context-manager")
    property_ = make_property(name="Context Court")
    unit = make_unit(property_, identifier="Suite 1")
    tenant = make_tenant(username="maint-context-tenant", first_name="Ada", last_name="One")
    lease = make_lease(unit, tenants=[tenant])
    ticket = maintenance_services.create_request(
        actor=manager,
        property=property_,
        unit=unit,
        title="Leaking tap",
        description="The kitchen tap is leaking.",
        category="plumbing",
    )
    maintenance_services.share_request(
        ticket, actor=manager, lease=lease, introduction="Please take a look."
    )
    client.force_login(manager)

    queue = client.get(reverse("maintenance:list")).content.decode()
    assert "Work queue" in queue
    assert "Leaking tap" in queue
    assert reverse("maintenance:detail", args=[ticket.public_id]) in queue

    detail = client.get(reverse("maintenance:detail", args=[ticket.public_id])).content.decode()
    assert "Open property" in detail
    assert "Open unit" in detail
    assert "Open tenancy" in detail
    assert reverse("portfolio:property-detail", args=[property_.pk]) in detail
    assert reverse("portfolio:unit-detail", args=[unit.pk]) in detail
    assert reverse("leases:lease-detail", args=[lease.pk]) in detail


def test_conversation_opens_the_tenancy_and_property(client):
    from tests.test_communications import start

    manager = make_manager(username="inbox-context-manager")
    property_ = make_property(name="Inbox Court")
    unit = make_unit(property_, identifier="Suite 2")
    tenant = make_tenant(username="inbox-context-tenant", first_name="Ada", last_name="One")
    lease = make_lease(unit, tenants=[tenant])
    message = start(manager, lease, tenant=tenant, body="A question")
    conversation = message.conversation
    client.force_login(manager)

    body = client.get(
        reverse("communications:conversation", args=[conversation.public_id])
    ).content.decode()
    assert "Open tenancy" in body
    assert "Open property" in body
    assert reverse("leases:lease-detail", args=[lease.pk]) in body
    assert reverse("portfolio:property-detail", args=[property_.pk]) in body
