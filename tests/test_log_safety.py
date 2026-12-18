"""Credential links must not survive in application access logs."""

import logging
from datetime import timedelta
from types import SimpleNamespace

from config.gunicorn_logging import CredentialSafeLogger
from config.log_safety import CredentialRedactionFilter, redact_credential_paths


def test_invitation_and_reset_tokens_are_redacted_in_log_lines():
    lines = [
        "GET /account/password-reset/uidvalue/tokenvalue/ HTTP/1.1",
        "POST /account/invite/uidvalue/tokenvalue/ HTTP/1.1",
        "https://rhp.example.com/account/password-reset/uidvalue/tokenvalue/",
        "GET /account%2Finvite%2Fuidvalue%2Ftokenvalue%2F HTTP/1.1",
    ]

    for line in lines:
        redacted = redact_credential_paths(line)
        assert "uidvalue" in redacted
        assert "tokenvalue" not in redacted
        assert "<redacted>" in redacted


def test_ordinary_routes_and_queries_are_left_alone():
    line = "GET /manage/properties/?search=cedar HTTP/1.1"

    assert redact_credential_paths(line) == line


def test_encoded_controls_stay_escaped_in_a_credential_log_line():
    line = "GET /account%2Finvite%2Fuidvalue%2Ftokenvalue%0d%0aFORGED HTTP/1.1"

    redacted = redact_credential_paths(line)

    assert "\r" not in redacted
    assert "\n" not in redacted
    assert "\\u000d" in redacted
    assert "\\u000a" in redacted
    assert "tokenvalue" not in redacted


def test_logging_filter_redacts_the_rendered_message():
    record = logging.LogRecord(
        "apps.accounts",
        logging.WARNING,
        __file__,
        1,
        "GET %s HTTP/1.1",
        ("/account/invite/uidvalue/tokenvalue/",),
        None,
    )

    assert CredentialRedactionFilter().filter(record) is True
    assert "tokenvalue" not in record.getMessage()
    assert "<redacted>" in record.getMessage()


def test_gunicorn_atoms_redact_tokens_and_drop_the_referrer():
    logger = CredentialSafeLogger.__new__(CredentialSafeLogger)
    response = SimpleNamespace(status="200 OK", sent=123, headers={})
    request = SimpleNamespace(headers={})
    environ = {
        "REQUEST_METHOD": "GET",
        "RAW_URI": "/account/invite/uidvalue/tokenvalue/",
        "PATH_INFO": "/account/invite/uidvalue/tokenvalue/",
        "QUERY_STRING": "",
        "SERVER_PROTOCOL": "HTTP/1.1",
        "REMOTE_ADDR": "127.0.0.1",
        "HTTP_REFERER": "https://example.test/?token=secret-referrer",
    }

    atoms = logger.atoms(response, request, environ, timedelta(milliseconds=5))

    assert "tokenvalue" not in atoms["r"]
    assert "tokenvalue" not in atoms["U"]
    assert "uidvalue" not in atoms["r"]
    assert atoms["f"] == "-"
