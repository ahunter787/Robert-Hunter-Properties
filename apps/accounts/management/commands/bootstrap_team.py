"""Create the two RHP team accounts on a clean database.

This deliberately creates no portfolio, tenant, lease or demo data. The owner
creates those records through the portal. Passwords are prompted or supplied by
environment variables; they are never printed or committed.
"""

import getpass
import os

from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import Role, User


class Command(BaseCommand):
    help = "Create Robert (Owner) and Austin (team consultant) on an empty database."

    def add_arguments(self, parser):
        parser.add_argument("--owner-email", default=os.environ.get("RHP_OWNER_EMAIL", ""))
        parser.add_argument("--austin-email", default=os.environ.get("RHP_AUSTIN_EMAIL", ""))
        parser.add_argument("--owner-password", default=os.environ.get("RHP_OWNER_PASSWORD", ""))
        parser.add_argument("--austin-password", default=os.environ.get("RHP_AUSTIN_PASSWORD", ""))
        parser.add_argument(
            "--check",
            action="store_true",
            help="Check whether the team accounts already exist; write nothing.",
        )

    def handle(self, *args, **options):
        owner = User.objects.filter(username="robert").first()
        austin = User.objects.filter(username="austin").first()
        if options["check"]:
            if owner and austin:
                self.stdout.write(
                    self.style.SUCCESS(
                        "Robert and Austin exist; "
                        f"owner={owner.email or 'no email'}, "
                        f"consultant={austin.email or 'no email'}"
                    )
                )
                return
            raise CommandError("The Robert/Austin team accounts are not both present.")

        if owner or austin:
            raise CommandError(
                "A robert or austin account already exists. "
                "This command only bootstraps a clean database."
            )
        owner_email = options["owner_email"].strip()
        austin_email = options["austin_email"].strip()
        if not owner_email:
            owner_email = input("Robert's email: ").strip()
        if not austin_email:
            austin_email = input("Austin's email: ").strip()
        if not owner_email or not austin_email:
            raise CommandError("Both team email addresses are required.")

        owner_password = options["owner_password"] or getpass.getpass("Robert's password: ")
        austin_password = options["austin_password"] or getpass.getpass("Austin's password: ")
        if not owner_password or not austin_password:
            raise CommandError("Both team passwords are required.")

        owner = User.objects.create_superuser(
            username="robert",
            email=owner_email,
            password=owner_password,
            first_name="Robert",
            last_name="Hunter",
            role=Role.SUPERADMIN,
            is_owner=True,
            is_team_member=True,
        )
        austin = User.objects.create_user(
            username="austin",
            email=austin_email,
            password=austin_password,
            first_name="Austin",
            last_name="",
            role=Role.MANAGER,
            is_owner=False,
            is_team_member=True,
            is_staff=False,
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Created Robert (owner, id={owner.pk}) and Austin (team, id={austin.pk}). "
                "No portfolio or tenant data was created."
            )
        )
