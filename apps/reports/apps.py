from django.apps import AppConfig


class ReportsConfig(AppConfig):
    """Phase 10's staff search and the six reports (ADR-038)."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.reports"
    verbose_name = "Reporting and search"
