"""Gunicorn access logging that does not retain invitation/reset tokens."""

from gunicorn.glogging import Logger

from config.log_safety import CredentialRedactionFilter


class CredentialSafeLogger(Logger):
    """Mask credential-bearing request paths and omit referrers."""

    def setup(self, cfg):
        super().setup(cfg)
        for log in (self.error_log, self.access_log):
            if not any(isinstance(item, CredentialRedactionFilter) for item in log.filters):
                log.addFilter(CredentialRedactionFilter())

    def atoms(self, resp, req, environ, request_time):
        atoms = super().atoms(resp, req, environ, request_time)
        # Request targets can carry percent-encoded control characters and
        # credential tokens. The method/status/time remain useful without
        # copying any untrusted target into the access log.
        atoms["r"] = (
            f"{environ.get('REQUEST_METHOD', '-')} <request target redacted> "
            f"{environ.get('SERVER_PROTOCOL', '-')}"
        )
        atoms["U"] = "<request target redacted>"
        atoms["q"] = "-"
        atoms["f"] = "-"
        return atoms
