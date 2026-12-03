"""E6 posting: a post-tenancy charge is AR against the account its reason names, and a
withheld deposit applied to it clears the receivable without inventing a receipt.

Charge-then-apply is the documented method (ADR-032 §9): the charge raises the income, the
deposit application moves the liability to AR, and nothing is posted for the withholding
itself.
"""

from decimal import Decimal

import pytest
from django.utils import timezone

from apps.accounting import services as accounting
from apps.accounting.models import JournalEntry
from apps.ledger import deposits
from apps.ledger.models import (
    ChargeKind,
    DepositKind,
    FundsApplication,
    PostTenancyReason,
)
from apps.ledger.services import create_charge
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


def a_charge(lease, reason, *, amount=AMOUNT, evidence=None):
    if evidence is None and reason != PostTenancyReason.UNPAID_RENT:
        evidence = (make_document(lease=lease, title=f"Evidence for {reason}"),)
    return create_charge(
        lease,
        description=f"Post-tenancy {reason.lower()}",
        amount=amount,
        due_date=TODAY,
        kind=ChargeKind.POST_TENANCY,
        post_tenancy_reason=reason,
        lease_clause="Clause 14 — damage, cleaning and unpaid sums",
        evidence=evidence or (),
    )


def entry_for(source_key):
    return JournalEntry.objects.get(source_key=source_key)


def income_code(entry):
    return next(
        line.account.code
        for line in entry.lines.select_related("account")
        if line.account.code != "1200"
    )


@pytest.mark.parametrize(
    ("reason", "code"),
    [
        (PostTenancyReason.DAMAGE, "4350"),
        (PostTenancyReason.CLEANING, "4350"),
        (PostTenancyReason.UNPAID_RENT, "4000"),
        (PostTenancyReason.NSF, "4900"),
        (PostTenancyReason.EARLY_TERMINATION, "4900"),
        (PostTenancyReason.OTHER, "4900"),
    ],
)
def test_the_reason_code_decides_the_income_account(reason, code):
    lease = an_ended_lease()

    charge = a_charge(lease, reason)

    entry = entry_for(f"charge:{charge.pk}:created")
    assert income_code(entry) == code
    assert sum(line.debit for line in entry.lines.all()) == sum(
        line.credit for line in entry.lines.all()
    )
    assert accounting.account_balance("1200") == AMOUNT


def test_a_withheld_deposit_applied_to_the_charge_clears_the_receivable():
    lease = make_lease()
    deposits.record(
        lease,
        kind=DepositKind.RECEIVED,
        amount=Decimal("500.00"),
        date=TODAY,
        method="CHECK",
    )

    lease.status = "ENDED"
    lease.ended_on = TODAY
    lease.end_reason = "END_OF_TERM"
    lease.save(update_fields=["status", "ended_on", "end_reason"])

    withheld = deposits.record(
        lease,
        kind=DepositKind.WITHHELD,
        amount=AMOUNT,
        date=TODAY,
        reason="Wall repair",
    )
    charge = a_charge(lease, PostTenancyReason.DAMAGE)

    FundsApplication.objects.create(
        lease=lease,
        source_deposit=withheld,
        target=charge,
        amount=AMOUNT,
        created_by=make_manager(),
    )

    assert accounting.account_balance("1200") == Decimal("0.00")
    assert accounting.account_balance("2300") == Decimal("250.00")
    tie = accounting.deposit_control_tie()
    assert tie["difference"] == Decimal("0.00")
