"""B3 manual matching and OFX import.

Auto-matching is exact and date-bounded; a person matches what it deliberately leaves
alone. The guard rails stay — same bank account, same signed amount, one-to-one, not yet
reconciled — and every manual act is audited.
"""

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.accounting import bank_ofx, services
from apps.accounting.models import BankAccount
from apps.audit.models import AuditAction, AuditEvent
from tests.factories import make_admin, make_manager

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()
ZERO = Decimal("0.00")
_counter = 0


def manager():
    global _counter
    _counter += 1
    return make_manager(username=f"matching-manager-{_counter}")


def bank(name="Operating", code="1110"):
    from apps.accounting.models import ChartAccount

    return BankAccount.objects.create(
        name=name,
        institution="Test Bank",
        last_four="1234",
        kind="OPERATING",
        chart_account=ChartAccount.objects.get(code=code),
    )


def bank_line(movement, code="1110"):
    """The journal line on the bank's own chart account, not the counterpart."""
    return movement.journal.lines.get(account__code=code)


def a_late_cheque(b):
    """A movement the auto-matcher leaves alone: 30 days before the statement line."""
    return services.record_bank_movement(
        b, date=TODAY - dt.timedelta(days=30), kind="DEPOSIT", amount=Decimal("100.00")
    )


def statement_with(b, amount=Decimal("100.00"), date=TODAY):
    return services.import_bank_statement(
        b,
        period_start=date,
        period_end=date,
        opening_balance=ZERO,
        closing_balance=amount,
        rows=[
            {
                "date": date,
                "description": "Cheque cleared late",
                "amount": amount,
                "reference": "1042",
            }
        ],
        actor=manager(),
    )


def a_second_statement(b):
    day = TODAY - dt.timedelta(days=1)
    return services.import_bank_statement(
        b,
        period_start=day,
        period_end=day,
        opening_balance=ZERO,
        closing_balance=Decimal("100.00"),
        rows=[
            {
                "date": day,
                "description": "Same amount",
                "amount": Decimal("100.00"),
                "reference": "X",
            }
        ],
        actor=manager(),
    )


def test_a_late_cheque_is_matched_by_hand():
    b = bank()
    movement = a_late_cheque(b)
    statement = statement_with(b)
    line = statement.lines.get()

    assert line.matched_journal_line is None

    services.match_statement_line(statement, line, bank_line(movement), actor=manager())

    line.refresh_from_db()
    assert line.matched_journal_line is not None
    assert line.matched_journal_line.entry.pk == movement.journal.pk
    assert AuditEvent.objects.filter(action=AuditAction.BANK_LINE_MATCHED).exists()


def test_a_manual_match_can_be_taken_back_before_reconciliation():
    b = bank()
    movement = a_late_cheque(b)
    statement = statement_with(b)
    line = statement.lines.get()
    services.match_statement_line(statement, line, bank_line(movement), actor=manager())

    services.unmatch_statement_line(statement, line, actor=manager())

    line.refresh_from_db()
    assert line.matched_journal_line is None
    assert AuditEvent.objects.filter(action=AuditAction.BANK_LINE_UNMATCHED).exists()


def test_amounts_must_agree():
    b = bank()
    a_late_cheque(b)
    statement = statement_with(b, amount=Decimal("99.00"))
    line = statement.lines.get()
    movement = services.record_bank_movement(
        b, date=TODAY, kind="DEPOSIT", amount=Decimal("100.00"), actor=manager()
    )

    with pytest.raises(ValidationError, match="same amount"):
        services.match_statement_line(statement, line, bank_line(movement), actor=manager())


def test_the_movement_must_be_on_this_bank_account():
    b = bank()
    other = bank(name="Deposit/escrow", code="1120")
    movement = services.record_bank_movement(
        other, date=TODAY, kind="DEPOSIT", amount=Decimal("100.00"), actor=manager()
    )
    statement = statement_with(b)

    with pytest.raises(ValidationError, match="not on this bank account"):
        services.match_statement_line(
            statement, statement.lines.get(), bank_line(movement, code="1120"), actor=manager()
        )


def test_a_reconciled_statement_is_closed_to_matching():
    b = bank()
    movement = a_late_cheque(b)
    statement = statement_with(b)
    line = statement.lines.get()
    services.match_statement_line(statement, line, bank_line(movement), actor=manager())
    services.reconcile_bank_statement(statement, actor=manager())

    with pytest.raises(ValidationError, match="reconciled"):
        services.unmatch_statement_line(statement, line, actor=manager())


def test_a_reconciled_statement_is_closed_to_auto_matching():
    b = bank()
    movement = a_late_cheque(b)
    statement = statement_with(b)
    line = statement.lines.get()
    services.match_statement_line(statement, line, bank_line(movement), actor=manager())
    services.reconcile_bank_statement(statement, actor=manager())

    with pytest.raises(ValidationError, match="reconciled"):
        services.auto_match_statement(statement)


def test_one_movement_matches_one_line():
    b = bank()
    movement = a_late_cheque(b)
    statement = statement_with(b)
    line = statement.lines.get()
    services.match_statement_line(statement, line, bank_line(movement), actor=manager())

    second = a_second_statement(b)

    with pytest.raises(ValidationError, match="already matched"):
        services.match_statement_line(
            second, second.lines.get(), bank_line(movement), actor=manager()
        )


def test_the_screen_matches_a_line_by_hand(client):
    b = bank()
    movement = a_late_cheque(b)
    statement = statement_with(b)
    line = statement.lines.get()
    client.force_login(make_admin(username="bank-match-admin"))

    response = client.post(
        reverse("accounting:statement-detail", args=[statement.pk]),
        {
            "action": "manual-match",
            "line": line.pk,
            "journal_line": bank_line(movement).pk,
        },
    )

    assert response.status_code == 302
    line.refresh_from_db()
    assert line.matched_journal_line is not None


def test_csv_is_not_ofx():
    assert not bank_ofx.is_ofx("date,description,amount\n2026-01-01,Rent,100.00\n")


def test_ofx_sgml_parses():
    rows = bank_ofx.parse(
        "OFXHEADER:100\nDATA:OFXSGML\nVERSION:102\n\n"
        "<OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS>"
        "<BANKACCTFROM><BANKID>123<ACCTID>987654321<ACCTTYPE>CHECKING</BANKACCTFROM>"
        "<BANKTRANLIST>"
        "<STMTTRN><TRNTYPE>CREDIT<DTPOSTED>20261201<TRNAMT>100.00<FITID>20261201001"
        "<NAME>RENT DEPOSIT</STMTTRN>"
        "<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20261202<TRNAMT>-25.00<FITID>20261202001"
        "<NAME>VENDOR<MEMO>REPAIR</STMTTRN>"
        "</BANKTRANLIST></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>"
    )

    assert len(rows) == 2
    assert rows[0]["amount"] == Decimal("100.00")
    assert rows[0]["date"] == dt.date(2026, 12, 1)
    assert rows[0]["reference"] == "20261201001"
    assert rows[1]["amount"] == Decimal("-25.00")
    assert rows[1]["description"] == "VENDOR — REPAIR"


def test_ofx_xml_parses():
    rows = bank_ofx.parse(
        "<OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS>"
        "<BANKACCTFROM><ACCTID>987654321</BANKACCTFROM>"
        "<BANKTRANLIST><STMTTRN><TRNTYPE>CREDIT</TRNTYPE>"
        "<DTPOSTED>20261201120000</DTPOSTED><TRNAMT>42.50</TRNAMT>"
        "<FITID>ABC1</FITID><NAME>Deposit</NAME>"
        "</STMTTRN></BANKTRANLIST></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>"
    )

    assert rows[0]["amount"] == Decimal("42.50")
    assert rows[0]["date"] == dt.date(2026, 12, 1)


def test_multiple_accounts_are_refused():
    with pytest.raises(ValidationError, match="more than one account"):
        bank_ofx.parse(
            "<OFX><STMTTRN><DTPOSTED>20261201<TRNAMT>1.00</STMTTRN><ACCTID>111<ACCTID>222</OFX>"
        )


def test_a_file_without_transactions_is_refused():
    with pytest.raises(ValidationError, match="no transactions"):
        bank_ofx.parse("<OFX><BANKTRANLIST></BANKTRANLIST></OFX>")


def test_a_bad_amount_is_refused():
    with pytest.raises(ValidationError, match="not a number"):
        bank_ofx.parse("<OFX><ACCTID>1<STMTTRN><DTPOSTED>20261201<TRNAMT>abc</STMTTRN></OFX>")


@pytest.mark.django_db(transaction=True, serialized_rollback=True)
def test_reconciliation_and_unmatch_cannot_both_succeed_concurrently():
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from django.db import close_old_connections, connections

    b = bank()
    movement = a_late_cheque(b)
    statement = statement_with(b)
    line = statement.lines.get()
    services.match_statement_line(statement, line, bank_line(movement), actor=manager())
    actor = manager()
    ready = Barrier(2)

    def reconcile():
        close_old_connections()
        try:
            ready.wait(timeout=10)
            services.reconcile_bank_statement(statement, actor=actor)
            return "reconciled"
        except ValidationError:
            return "reconcile-rejected"
        finally:
            connections.close_all()

    def unmatch():
        close_old_connections()
        try:
            ready.wait(timeout=10)
            services.unmatch_statement_line(statement, line, actor=actor)
            return "unmatched"
        except ValidationError:
            return "unmatch-rejected"
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda action: action(), (reconcile, unmatch)))

    assert sorted(outcomes) in (
        ["reconcile-rejected", "unmatched"],
        ["reconciled", "unmatch-rejected"],
    )
    statement.refresh_from_db()
    line.refresh_from_db()
    assert ("reconciled" in outcomes) == hasattr(statement, "reconciliation")
    assert (line.matched_journal_line_id is None) == ("unmatched" in outcomes)
