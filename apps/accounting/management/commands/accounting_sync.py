"""Post every existing kernel source event to the GL, idempotently.

This command is the support path; the office uses the same service from **Book checks**
(ADR-039). Both call :func:`apps.accounting.services.sync_pending`, so they cannot diverge.
"""

from django.core.management.base import BaseCommand

from apps.accounting import services


class Command(BaseCommand):
    help = "Post existing charges, payments and credit applications to the general ledger."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run", action="store_true", help="Report what is missing without writing."
        )

    def handle(self, *args, **options):
        counts = services.sync_pending(dry_run=options["dry_run"])
        verb = "would post" if options["dry_run"] else "posted"
        self.stdout.write(
            self.style.SUCCESS(
                f"{verb} {counts['posted']}; already present {counts['already']}; "
                f"not postable {counts['skipped']}."
            )
        )
