"""Keep credential-bearing links out of application logs."""

import logging
import re
import unicodedata
from urllib.parse import unquote

_CREDENTIAL_PATH = re.compile(
    r"((?:^|/)(?:account|accounts)/"
    r"(?:invite|password-reset|password-reset-confirm)/[^/\s?]+/)[^/\s?]+"
)


def redact_credential_paths(value: str) -> str:
    """Mask the final token segment of invitation and password-reset links."""
    if not isinstance(value, str):
        return value
    original = value
    # Gunicorn's request line uses the undecoded raw URI. A client can
    # percent-encode the route, so redact the decoded spelling it may arrive as.
    for _ in range(2):
        decoded = unquote(value)
        redacted = _CREDENTIAL_PATH.sub(r"\1<redacted>", decoded)
        if redacted != decoded:
            return _escape_controls(redacted)
        if decoded == value:
            break
        value = decoded
    return original


def _escape_controls(value: str) -> str:
    """Never turn an encoded control character into a live log-injection byte."""
    return "".join(
        f"\\u{ord(character):04x}" if unicodedata.category(character) == "Cc" else character
        for character in value
    )


class CredentialRedactionFilter(logging.Filter):
    """Apply the credential-path redactor to every message on a handler."""

    def filter(self, record):
        record.msg = redact_credential_paths(record.getMessage())
        record.args = ()
        return True
