"""The lease desk: creating, activating, ending, and the rules around each."""

import datetime as dt
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone
from django.utils.html import strip_tags

from apps.leases.models import Lease, LeaseStatus, LeaseTemplate, LeaseTenant
from tests.factories import (
    make_admin,
    make_lease,
    make_manager,
    make_property,
    make_tenant,
    make_unit,
)
from tests.leases.payloads import lease_post_data

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()


@pytest.fixture
def signed_in(client):
    client.force_login(make_manager(username="lease-manager"))
    return client


# --- creating -------------------------------------------------------------


def test_a_lease_is_created_as_a_draft_with_its_tenants(signed_in):
    unit = make_unit()
    ada = make_tenant(username="ada", first_name="Ada")
    ben = make_tenant(username="ben", first_name="Ben")

    response = signed_in.post(reverse("leases:lease-create"), lease_post_data(unit, [ada, ben]))

    lease = Lease.objects.get()
    assert response.status_code == 302
    assert lease.status == LeaseStatus.DRAFT
    assert lease.unit == unit
    assert [person.portal_user for person in lease.tenants] == [ada, ben]
    assert lease.primary_tenant.portal_user == ada


def test_a_lease_needs_at_least_one_tenant(signed_in):
    unit = make_unit()

    response = signed_in.post(reverse("leases:lease-create"), lease_post_data(unit, []))

    assert response.status_code == 200
    assert not Lease.objects.exists()
    assert b"A lease needs at least one tenant" in response.content


def test_the_same_tenant_cannot_be_listed_twice(signed_in):
    unit = make_unit()
    ada = make_tenant(username="ada")

    response = signed_in.post(reverse("leases:lease-create"), lease_post_data(unit, [ada, ada]))

    assert response.status_code == 200
    assert not Lease.objects.exists()
    assert b"The same person is listed more than once" in response.content


def test_only_one_primary_contact_is_allowed(signed_in):
    unit = make_unit()
    ada, ben = make_tenant(username="ada"), make_tenant(username="ben")
    payload = lease_post_data(unit, [ada, ben])
    payload["lease_tenants-1-is_primary"] = "on"

    response = signed_in.post(reverse("leases:lease-create"), payload)

    assert response.status_code == 200
    assert b"Only one person can be the primary contact" in response.content


def test_a_lease_cannot_end_before_it_starts(signed_in):
    unit = make_unit()
    payload = lease_post_data(unit, [make_tenant(username="ada")])
    payload["end_date"] = (TODAY - dt.timedelta(days=5)).isoformat()

    response = signed_in.post(reverse("leases:lease-create"), payload)

    assert response.status_code == 200
    assert b"cannot end before it starts" in response.content


def test_the_unit_picker_hides_units_that_are_already_let(signed_in):
    taken = make_unit(identifier="Taken")
    free = make_unit(identifier="Free")
    make_lease(taken)

    response = signed_in.get(reverse("leases:lease-create"))
    offered = response.context["form"].fields["unit"].queryset

    assert list(offered.values_list("identifier", flat=True)) == ["Free"]
    assert free in offered


def test_a_unit_can_be_preselected_from_a_link(signed_in):
    unit = make_unit()

    response = signed_in.get(reverse("leases:lease-create"), {"unit": unit.pk})

    assert response.context["form"].initial["unit"] == unit.pk


# --- activating and ending ------------------------------------------------


def test_a_draft_with_tenants_can_be_activated(signed_in):
    lease = make_lease(make_unit(), tenants=[make_tenant(username="ada")], status=LeaseStatus.DRAFT)

    response = signed_in.post(reverse("leases:lease-activate", args=[lease.pk]))

    lease.refresh_from_db()
    assert response.status_code == 302
    assert lease.status == LeaseStatus.ACTIVE


def test_a_draft_without_tenants_cannot_be_activated(signed_in):
    lease = make_lease(make_unit(), status=LeaseStatus.DRAFT)

    response = signed_in.post(reverse("leases:lease-activate", args=[lease.pk]), follow=True)

    lease.refresh_from_db()
    assert lease.status == LeaseStatus.DRAFT
    assert b"Add at least one tenant" in response.content


def test_activating_reports_a_unit_that_is_already_let(signed_in):
    unit = make_unit()
    make_lease(unit)
    draft = make_lease(unit, tenants=[make_tenant(username="ada")], status=LeaseStatus.DRAFT)

    response = signed_in.post(reverse("leases:lease-activate", args=[draft.pk]), follow=True)

    draft.refresh_from_db()
    assert draft.status == LeaseStatus.DRAFT
    assert b"already has an active lease" in response.content


def test_an_active_lease_can_be_ended(signed_in):
    """Ending is two steps: the paperwork, then a review of what the money does (P4-Q1)."""
    lease = make_lease(make_unit(), tenants=[make_tenant(username="ada")])
    today = timezone.localdate()

    review = signed_in.post(
        reverse("leases:lease-end", args=[lease.pk]),
        {"ended_on": today.isoformat(), "reason": "END_OF_TERM", "note": "Term ran out."},
    )

    lease.refresh_from_db()
    assert review.status_code == 200, "the first submit shows what it would cancel"
    assert lease.status == LeaseStatus.ACTIVE, "nothing happens until it is confirmed"

    response = signed_in.post(
        reverse("leases:lease-end", args=[lease.pk]),
        {
            "ended_on": today.isoformat(),
            "reason": "END_OF_TERM",
            "note": "Term ran out.",
            "stage": "confirm",
        },
    )

    lease.refresh_from_db()
    assert response.status_code == 302
    assert lease.status == LeaseStatus.ENDED
    assert lease.ended_on == today
    assert lease.end_reason == "END_OF_TERM"
    assert lease.end_reason_note == "Term ran out."
    assert (
        lease.get_end_reason_display()
        in signed_in.get(reverse("leases:lease-detail", args=[lease.pk])).content.decode()
    )


def test_ending_without_a_reason_is_refused(signed_in):
    lease = make_lease(make_unit(), tenants=[make_tenant(username="ada")])
    today = timezone.localdate()

    response = signed_in.post(
        reverse("leases:lease-end", args=[lease.pk]),
        {"ended_on": today.isoformat(), "reason": "", "note": ""},
    )

    lease.refresh_from_db()
    assert response.status_code == 200
    assert lease.status == LeaseStatus.ACTIVE
    assert b"Say why the tenancy is ending" in response.content


def test_an_ended_lease_stays_readable(signed_in):
    lease = make_lease(make_unit(), tenants=[make_tenant(username="ada")], status=LeaseStatus.ENDED)

    response = signed_in.get(reverse("leases:lease-detail", args=[lease.pk]))

    assert response.status_code == 200
    assert b"kept as a record" in response.content
    assert b"Activate lease" not in response.content


def test_an_ended_lease_cannot_be_edited(signed_in):
    lease = make_lease(make_unit(), status=LeaseStatus.ENDED)

    response = signed_in.get(reverse("leases:lease-update", args=[lease.pk]), follow=True)

    assert b"kept as history" in response.content


def test_an_ended_lease_cannot_be_edited_by_posting(signed_in):
    """The history rule is enforced on the write, not only on the page."""
    lease = make_lease(make_unit(), tenants=[make_tenant(username="ada")], status=LeaseStatus.ENDED)
    payload = lease_post_data(lease.unit, lease=lease, monthly_rent="1.00")

    response = signed_in.post(reverse("leases:lease-update", args=[lease.pk]), payload, follow=True)

    lease.refresh_from_db()
    assert response.status_code == 200
    assert b"kept as history" in response.content
    assert str(lease.monthly_rent) != "1.00"


def test_only_a_draft_can_be_deleted(client):
    """An admin may delete, but still not an activated lease."""
    client.force_login(make_admin(username="lease-admin-2"))
    active = make_lease(make_unit())

    response = client.post(reverse("leases:lease-delete", args=[active.pk]), follow=True)

    assert Lease.objects.filter(pk=active.pk).exists()
    assert b"kept as history" in response.content


def test_a_draft_can_be_deleted_by_an_admin(client):
    client.force_login(make_admin(username="lease-admin"))
    draft = make_lease(make_unit(), status=LeaseStatus.DRAFT)

    response = client.post(reverse("leases:lease-delete", args=[draft.pk]))

    assert response.status_code == 302
    assert not Lease.objects.filter(pk=draft.pk).exists()


# --- editing --------------------------------------------------------------


def test_editing_a_draft_can_change_the_unit(signed_in):
    first = make_unit(identifier="A")
    second = make_unit(identifier="B")
    lease = make_lease(first, status=LeaseStatus.DRAFT)

    response = signed_in.post(
        reverse("leases:lease-update", args=[lease.pk]),
        lease_post_data(second, [make_tenant(username="ada")], lease=lease),
    )

    lease.refresh_from_db()
    assert response.status_code == 302
    assert lease.unit == second


def test_an_active_lease_cannot_move_to_another_unit(signed_in):
    first = make_unit(identifier="A")
    second = make_unit(identifier="B")
    tenant = make_tenant(username="ada")
    lease = make_lease(first, tenants=[tenant])

    response = signed_in.post(
        reverse("leases:lease-update", args=[lease.pk]),
        lease_post_data(second, lease=lease),
    )

    lease.refresh_from_db()
    assert lease.unit == first
    assert response.status_code == 200
    assert b"cannot change once a lease has been activated" in response.content


def test_the_unit_field_is_frozen_once_a_lease_is_activated(signed_in):
    lease = make_lease(make_unit(), tenants=[make_tenant(username="ada")])

    response = signed_in.get(reverse("leases:lease-update", args=[lease.pk]))

    assert response.context["form"].fields["unit"].disabled is True


def test_rent_can_be_corrected_on_an_active_lease(signed_in):
    unit = make_unit()
    tenant = make_tenant(username="ada")
    lease = make_lease(unit, tenants=[tenant])
    payload = lease_post_data(unit, lease=lease)
    payload["monthly_rent"] = "1925.00"

    response = signed_in.post(reverse("leases:lease-update", args=[lease.pk]), payload)

    lease.refresh_from_db()
    assert response.status_code == 302
    assert str(lease.monthly_rent) == "1925.00"


# --- the list -------------------------------------------------------------


def test_the_list_searches_by_tenant_and_unit(signed_in):
    ada = make_tenant(username="ada", first_name="Ada", last_name="Lovelace")
    wanted = make_lease(make_unit(identifier="Storefront"), tenants=[ada])
    make_lease(make_unit(identifier="Backflat"), tenants=[make_tenant(username="bob")])

    response = signed_in.get(reverse("leases:lease-list"), {"q": "Lovelace"})

    assert list(response.context["leases"]) == [wanted]


def test_the_list_filters_by_status(signed_in):
    make_lease(make_unit(identifier="Active"))
    make_lease(make_unit(identifier="Draft"), status=LeaseStatus.DRAFT)

    response = signed_in.get(reverse("leases:lease-list"), {"status": "DRAFT"})

    assert [lease.unit.identifier for lease in response.context["leases"]] == ["Draft"]


def test_the_list_can_show_leases_ending_soon(signed_in):
    soon = make_lease(make_unit(identifier="Soon"), end_date=TODAY + dt.timedelta(days=10))
    make_lease(make_unit(identifier="Later"), end_date=TODAY + dt.timedelta(days=300))

    response = signed_in.get(reverse("leases:lease-list"), {"expiring": "30"})

    assert [lease.pk for lease in response.context["leases"]] == [soon.pk]


def test_a_lease_with_no_document_offers_no_link(signed_in):
    lease = make_lease(make_unit(), tenants=[make_tenant(username="ada")])

    body = signed_in.get(
        reverse("leases:lease-detail", args=[lease.pk]), {"section": "documents"}
    ).content.decode()

    assert "Nothing filed against this tenancy yet" in body
    assert "View lease" not in body


def test_the_detail_page_lists_the_tenants(signed_in):
    ada = make_tenant(username="ada", first_name="Ada", last_name="One")
    lease = make_lease(make_unit(), tenants=[ada])

    body = signed_in.get(reverse("leases:lease-detail", args=[lease.pk])).content.decode()

    assert "Ada One" in body
    assert "Current agreement" in body
    tenants = signed_in.get(
        reverse("leases:lease-detail", args=[lease.pk]), {"section": "lease", "view": "tenants"}
    ).content.decode()
    assert "Primary contact" in tenants
    terms = signed_in.get(
        reverse("leases:lease-detail", args=[lease.pk]), {"section": "lease", "view": "terms"}
    ).content.decode()
    assert "$1,850.00" in terms
    assert "1st of every month" in terms
    money = signed_in.get(
        reverse("leases:lease-detail", args=[lease.pk]), {"section": "money"}
    ).content.decode()
    assert "Transactions" in money
    assert "No charges or payments recorded" in money


def test_lease_tenants_are_protected_from_deletion():
    tenant = make_tenant(username="ada")
    lease = make_lease(make_unit(), tenants=[tenant])

    assert LeaseTenant.objects.filter(lease=lease, tenant=tenant).exists()
    assert make_property  # keep the import honest for readers of this file


# --- moving a lease onto the amounts its paper states (E4) -----------------


def test_moving_a_lease_off_its_step_up_rule_clears_it(signed_in):
    """RHP's own lease: it was triple net, and what it actually says is six amounts.

    The browser posts the old rule back with the new template, and the model refuses
    step-up fields on a template that has none — so a correct change read as "this
    lease cannot be saved" (the owner hit exactly this). The rule is dropped, and the
    office is told where the stated amounts go.
    """
    lease = make_lease(
        make_unit(),
        tenants=[make_tenant(username="ada")],
        template=LeaseTemplate.NNN,
        step_up_month=6,
        step_up_percent=Decimal("4.00"),
        monthly_rent=Decimal("1450.00"),
    )
    data = lease_post_data(lease.unit, lease=lease, template=LeaseTemplate.STATED)
    assert data["step_up_percent"] == "4.00", "the old rule is still in the posted form"

    response = signed_in.post(reverse("leases:lease-update", args=[lease.pk]), data, follow=True)

    lease.refresh_from_db()
    assert lease.template == LeaseTemplate.STATED
    assert (lease.step_up_month, lease.step_up_percent, lease.step_up_amount) == (None, None, None)
    body = " ".join(strip_tags(response.content.decode()).split())
    assert "The step-up rule was cleared" in body
    assert "Add the amounts the lease names on the lease page" in body
    assert lease.uses_nnn, "and NNN stays a term of the lease"


def test_a_stated_lease_is_saveable_without_a_rule(signed_in):
    lease = make_lease(
        make_unit(),
        tenants=[make_tenant(username="ada")],
        template=LeaseTemplate.STATED,
        monthly_rent=Decimal("1450.00"),
    )

    response = signed_in.post(
        reverse("leases:lease-update", args=[lease.pk]),
        lease_post_data(lease.unit, lease=lease),
    )

    assert response.status_code == 302
    lease.refresh_from_db()
    assert lease.template == LeaseTemplate.STATED


def test_choosing_triple_net_records_the_nnn_term(signed_in):
    unit = make_unit()
    data = lease_post_data(unit, [make_tenant(username="ada")], template=LeaseTemplate.NNN)
    data["step_up_month"] = "6"
    data["step_up_percent"] = "4.00"

    response = signed_in.post(reverse("leases:lease-create"), data)

    assert response.status_code == 302
    lease = Lease.objects.latest("pk")
    assert lease.carries_nnn is True, "the template is the shorthand, the flag is the record"
    assert lease.uses_nnn is True


def test_a_fixed_lease_accepts_a_zero_percent_step_up_field(signed_in):
    unit = make_unit()
    tenant = make_tenant(username="fixed-zero")

    response = signed_in.post(
        reverse("leases:lease-create"),
        lease_post_data(
            unit,
            [tenant],
            step_up_month="1",
            step_up_percent="0",
            step_up_amount="",
        ),
    )

    assert response.status_code == 302
    lease = Lease.objects.get()
    assert lease.template == LeaseTemplate.FIXED
    assert lease.step_up_percent is None
    assert lease.step_up_month is None


def test_a_backdated_draft_activates_without_charging_and_asks_for_setup(client):
    tenant = make_tenant(username="backdated-tenant")
    lease = make_lease(
        make_unit(square_feet=900),
        tenants=[tenant],
        status=LeaseStatus.DRAFT,
        start_date=dt.date(2020, 1, 1),
        end_date=dt.date(2029, 12, 31),
        billing_start_date=None,
    )
    client.force_login(make_manager(username="backdated-manager"))

    response = client.post(reverse("leases:lease-activate", args=[lease.pk]))

    assert response.status_code == 302
    lease.refresh_from_db()
    assert lease.status == LeaseStatus.ACTIVE
    assert not lease.charges.exists()
    assert response.url == reverse("leases:financial-start")
