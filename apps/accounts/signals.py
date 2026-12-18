"""Record authentication attempts in the shared database throttle."""

from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.dispatch import receiver

from apps.accounts.throttle import LoginThrottle, client_ip


@receiver(user_login_failed)
def record_login_failure(sender, credentials, request=None, **kwargs):
    """Portal and Django-admin authentication failures share one budget."""
    LoginThrottle().record_failure(
        credentials.get("username", ""),
        client_ip(request) if request is not None else None,
    )


@receiver(user_logged_in)
def record_login_success(sender, request, user, **kwargs):
    LoginThrottle().record_success(
        user.get_username(),
        client_ip(request) if request is not None else None,
    )
