"""OFX statement parsing (B3: CSV/OFX first, no aggregator dependency).

OFX is what most banks offer instead of a CSV: a fixed schema that already carries a
transaction id, the posted date and a signed amount. This reads both the 1.x SGML form
(no tags closed) and the 2.x XML form with the standard library only.

A file that covers more than one account is refused: a statement belongs to one account,
and the import screen already asks which one.
"""

import datetime as dt
import re
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError

_TRANSACTION = re.compile(r"<STMTTRN>(.*?)</STMTTRN>", re.S | re.I)
_ACCOUNT = re.compile(r"<ACCTID>([^<\r\n]*)", re.I)
_OFX_MARK = re.compile(r"<OFX>", re.I)


def is_ofx(text: str) -> bool:
    """Whether this payload is OFX rather than CSV."""
    head = text[:2048].upper()
    return "OFXHEADER" in head or _OFX_MARK.search(text) is not None


def _tag(block: str, name: str) -> str:
    match = re.search(rf"<{name}>([^<\r\n]*)", block, re.I)
    return match.group(1).strip() if match else ""


def _date(value: str) -> dt.date:
    digits = re.sub(r"[^0-9]", "", value)
    if len(digits) < 8:
        raise ValidationError(f"Could not read the statement date {value!r}.")
    try:
        return dt.date(int(digits[0:4]), int(digits[4:6]), int(digits[6:8]))
    except ValueError as exc:
        raise ValidationError(f"Could not read the statement date {value!r}.") from exc


def parse(text: str) -> list[dict]:
    """Return rows with date, description, amount and optional reference."""
    if not is_ofx(text):
        raise ValidationError("That file is not an OFX statement.")
    accounts = {account.strip() for account in _ACCOUNT.findall(text) if account.strip()}
    if len(accounts) > 1:
        raise ValidationError(
            "That OFX file covers more than one account. Export one account's statement at a time."
        )
    blocks = _TRANSACTION.findall(text)
    if not blocks:
        raise ValidationError("The OFX file holds no transactions.")
    rows = []
    for block in blocks:
        raw_amount = _tag(block, "TRNAMT").replace(",", "").replace("$", "")
        try:
            amount = Decimal(raw_amount)
        except (InvalidOperation, AttributeError) as exc:
            raise ValidationError("A transaction amount is not a number.") from exc
        name = _tag(block, "NAME")
        memo = _tag(block, "MEMO")
        check_number = _tag(block, "CHECKNUM")
        transaction_id = _tag(block, "FITID")
        description = name or memo or "Bank transaction"
        if name and memo and memo not in name:
            description = f"{name} — {memo}"
        rows.append(
            {
                "date": _date(_tag(block, "DTPOSTED")),
                "description": description,
                "amount": amount,
                "reference": check_number or transaction_id,
            }
        )
    return rows
