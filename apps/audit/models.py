"""The audit trail: who changed what, and when.

Phase 4. A log line is not a record — it has no object the database knows about,
no actor it can join to, and it leaves with the log rotation. Anything that moves
money or changes a tenancy's status is appended here instead, in the same
transaction as the change itself, so a balance and the story of how it got there
can never disagree (ADR-008).

Events are append-only: they are never updated and never deleted.
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class AuditAction(models.TextChoices):
    LEASE_ACTIVATED = "LEASE_ACTIVATED", "Lease activated"
    LEASE_SCHEDULED = "LEASE_SCHEDULED", "Upcoming lease scheduled"
    LEASE_ONBOARDED = "LEASE_ONBOARDED", "Prior lease activity set up"
    LEASE_ENDED = "LEASE_ENDED", "Lease ended"
    LEASE_ARCHIVED = "LEASE_ARCHIVED", "Lease archived"
    LEASE_RESTORED = "LEASE_RESTORED", "Lease restored from archive"
    ACCOUNTING_OPENING_POSTED = "ACCOUNTING_OPENING_POSTED", "Opening balances posted"
    VENDOR_BILL_RECORDED = "VENDOR_BILL_RECORDED", "Vendor bill recorded"
    VENDOR_BILL_PAID = "VENDOR_BILL_PAID", "Vendor bill paid"
    BANK_MOVEMENT_RECORDED = "BANK_MOVEMENT_RECORDED", "Bank movement recorded"
    BANK_STATEMENT_IMPORTED = "BANK_STATEMENT_IMPORTED", "Bank statement imported"
    BANK_RECONCILED = "BANK_RECONCILED", "Bank statement reconciled"
    BANK_LINE_MATCHED = "BANK_LINE_MATCHED", "Statement line matched by hand"
    BANK_LINE_UNMATCHED = "BANK_LINE_UNMATCHED", "Statement line unmatched"
    ACCOUNTING_CLOSING_POSTED = "ACCOUNTING_CLOSING_POSTED", "Closing entry posted"
    OWNER_TRANSACTION_RECORDED = "OWNER_TRANSACTION_RECORDED", "Owner transaction recorded"
    ACCOUNTING_EXPORT_CREATED = "ACCOUNTING_EXPORT_CREATED", "Accounting export created"
    ACCOUNTING_SYNC_RUN = "ACCOUNTING_SYNC_RUN", "Pending accounting entries posted"
    INSURANCE_PROOF_SUBMITTED = "INSURANCE_PROOF_SUBMITTED", "Insurance proof submitted"
    INSURANCE_PROOF_REVIEWED = "INSURANCE_PROOF_REVIEWED", "Insurance proof reviewed"
    MOVE_OUT_DETAILS_UPDATED = "MOVE_OUT_DETAILS_UPDATED", "Move-out details updated"
    MOVE_OUT_STATEMENT_ISSUED = "MOVE_OUT_STATEMENT_ISSUED", "Move-out statement issued"
    LEASE_SETTLED = "LEASE_SETTLED", "Financial account settled"
    LEASE_REOPENED = "LEASE_REOPENED", "Financial account reopened"
    RENT_SCHEDULE_GENERATED = "RENT_SCHEDULE_GENERATED", "Rent schedule generated"
    RENT_PERIOD_CHANGED = "RENT_PERIOD_CHANGED", "Rent period changed"
    NNN_RATE_SET = "NNN_RATE_SET", "NNN amount set"
    NNN_PERIOD_GENERATED = "NNN_PERIOD_GENERATED", "NNN period generated"
    RESPONSIBILITY_CHANGED = "RESPONSIBILITY_CHANGED", "Expense recovery changed"
    RESPONSIBILITY_CYCLE_STAGED = "RESPONSIBILITY_CYCLE_STAGED", "Billing period scheduled"
    RESPONSIBILITY_SHARES_SET = "RESPONSIBILITY_SHARES_SET", "Unit amounts changed"
    CHARGE_CREATED = "CHARGE_CREATED", "Charge posted"
    DEPOSIT_CHANGED = "DEPOSIT_CHANGED", "Security deposit changed"
    CHARGE_ADJUSTED = "CHARGE_ADJUSTED", "Charge adjusted"
    PAYMENT_RECORDED = "PAYMENT_RECORDED", "Payment recorded"
    PAYMENT_CLEARED = "PAYMENT_CLEARED", "Payment cleared"
    PAYMENT_VOIDED = "PAYMENT_VOIDED", "Payment voided"
    PAYMENT_REVERSED = "PAYMENT_REVERSED", "Payment reversed"
    DOCUMENT_UPLOADED = "DOCUMENT_UPLOADED", "Document uploaded"
    DOCUMENT_REMOVED = "DOCUMENT_REMOVED", "Document removed"
    ROLE_CHANGED = "ROLE_CHANGED", "Role changed"
    MAINTENANCE_CHANGED = "MAINTENANCE_CHANGED", "Maintenance updated"
    MAINTENANCE_COST = "MAINTENANCE_COST", "Repair expense recorded"
    MAINTENANCE_RECHARGE = "MAINTENANCE_RECHARGE", "Repair charge posted"
    MAINTENANCE_FILE_REMOVED = "MAINTENANCE_FILE_REMOVED", "Maintenance attachment removed"
    COMMUNICATION_CHANGED = "COMMUNICATION_CHANGED", "Communication updated"


class AuditEventQuerySet(models.QuerySet):
    def for_lease(self, lease):
        """Everything recorded about one tenancy, newest first."""
        return self.filter(lease=lease)


class AuditEvent(models.Model):
    """One thing that happened, who did it, and to what."""

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_events",
        help_text="Null when the actor's account has since been removed.",
    )
    #: The tenancy this concerns, when there is one — the index the ledger reads.
    lease = models.ForeignKey(
        "leases.Lease",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_events",
    )
    action = models.CharField(max_length=32, choices=AuditAction.choices)
    object_type = models.CharField(
        max_length=64,
        blank=True,
        help_text='The model an event is about, as "app.Model".',
    )
    object_id = models.BigIntegerField(null=True, blank=True)
    summary = models.CharField(max_length=255)
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Small, JSON-safe facts about the event: amounts, dates, reasons.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    objects = AuditEventQuerySet.as_manager()

    class Meta:
        ordering = ("-created_at", "-pk")
        indexes = [
            models.Index(fields=["object_type", "object_id"], name="audit_target"),
            models.Index(fields=["lease", "created_at"], name="audit_lease_created"),
            models.Index(fields=["action", "created_at"], name="audit_action_created"),
            models.Index(fields=["created_at"], name="audit_created"),
        ]

    def __str__(self) -> str:
        return f"{self.get_action_display()}: {self.summary}"

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise ValidationError(
                "Audit events are append-only. Record a new event instead of changing this one."
            )
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Audit events are never deleted; they are the record.")
