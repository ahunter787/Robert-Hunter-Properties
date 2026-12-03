"""The rent ledger: charges, payments, and the rules that keep them honest.

Phase 4. Two things are deliberately absent here:

* **No balance column.** A balance is what the entries say it is; a wrong balance
  is a wrong entry, corrected by another entry, never by editing a number
  (ADR-008).
* **No stored charge status.** "Paid", "partly paid" and "overdue" are functions
  of the entries and the calendar, so they are derived — the opposite of
  ``Lease.status``, which is a fact somebody decided.

Entries are append-only. ``save()`` refuses to change a financial field and
``delete()`` refuses outright; a mistake is corrected with a reversal or an
adjustment row, both of which name the entry they correct.
"""

from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from apps.leases.models import ImmutableCutoverRecord, Lease, LeaseStatus

#: What an amount is never allowed to be.
MINIMUM_AMOUNT = Decimal("0.01")


class RepaymentPlan(ImmutableCutoverRecord):
    lease = models.ForeignKey(Lease, on_delete=models.PROTECT, related_name="repayment_plans")
    charge = models.ForeignKey("Charge", on_delete=models.PROTECT)
    previous = models.OneToOneField("self", null=True, blank=True, on_delete=models.PROTECT)
    monthly_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    first_due = models.DateField()
    agreed_on = models.DateField()
    agreement_source = models.CharField(max_length=500)
    explanation = models.CharField(max_length=1000)
    reason = models.CharField(max_length=1000)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    review_key = models.CharField(max_length=64, unique=True)


class RepaymentInstallment(ImmutableCutoverRecord):
    plan = models.ForeignKey(RepaymentPlan, on_delete=models.PROTECT, related_name="installments")
    key = models.UUIDField()
    due_date = models.DateField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        ordering = ("due_date", "pk")
        constraints = [
            models.UniqueConstraint(fields=["plan", "key"], name="repayment_version_key_unique"),
            models.CheckConstraint(
                condition=models.Q(amount__gte=MINIMUM_AMOUNT), name="repayment_positive"
            ),
        ]


class FundsApplication(ImmutableCutoverRecord):
    """An application or its exact release. Neither is a financial charge/receipt."""

    lease = models.ForeignKey(Lease, on_delete=models.PROTECT, related_name="funds_applications")
    source_payment = models.ForeignKey("Payment", null=True, blank=True, on_delete=models.PROTECT)
    source_charge = models.ForeignKey(
        "Charge",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="credit_applications",
    )
    #: A retained security deposit applied to a bill. It is not a new receipt: the money
    #: was already held as the tenant's, and this moves it against a charge (ADR-031).
    source_deposit = models.ForeignKey(
        "DepositEntry",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="funds_applications",
    )
    target = models.ForeignKey(
        "Charge", on_delete=models.PROTECT, related_name="funds_applications"
    )
    installment_key = models.UUIDField(null=True, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    reverses = models.OneToOneField(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="release"
    )
    is_credit = models.BooleanField(default=False)
    legacy_derived = models.BooleanField(default=False)
    reason = models.CharField(max_length=1000, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    review_key = models.CharField(max_length=100, blank=True, db_index=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gte=MINIMUM_AMOUNT), name="application_positive"
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        source_payment__isnull=False,
                        source_charge__isnull=True,
                        source_deposit__isnull=True,
                    )
                    | models.Q(
                        source_payment__isnull=True,
                        source_charge__isnull=False,
                        source_deposit__isnull=True,
                    )
                    | models.Q(
                        source_payment__isnull=True,
                        source_charge__isnull=True,
                        source_deposit__isnull=False,
                    )
                ),
                name="application_one_source",
            ),
        ]


class ChargeKind(models.TextChoices):
    RENT = "RENT", "Rent"
    NNN = "NNN", "NNN"
    #: A balance brought forward when a live tenancy is placed in RHP (E4).
    OPENING = "OPENING", "Brought forward"
    RESPONSIBILITY = "RESPONSIBILITY", "Responsibility"
    MANUAL = "MANUAL", "Manual charge"
    #: A remedial charge raised after a tenancy ends, carrying its just cause (E6).
    POST_TENANCY = "POST_TENANCY", "Post-tenancy"
    ADJUSTMENT = "ADJUSTMENT", "Adjustment"


class PostTenancyReason(models.TextChoices):
    """Why a charge may be raised after a tenancy ends (E6, P4-E6).

    The reason is the charge's just cause in a dispute: it says what the money is for, and
    it decides which income account the charge posts to.
    """

    DAMAGE = "DAMAGE", "Damage"
    CLEANING = "CLEANING", "Cleaning"
    UNPAID_RENT = "UNPAID_RENT", "Unpaid rent"
    NSF = "NSF", "Returned payment (NSF)"
    EARLY_TERMINATION = "EARLY_TERMINATION", "Early termination"
    OTHER = "OTHER", "Other"


#: The kinds a tenancy raises from its own schedule — one per month, from the lease. These
#: are what a close-out cancels when a tenancy ends (P4-Q2). A one-off charge, a brought-
#: forward balance or a correction is a decision somebody made; it is left for a person to
#: correct rather than swept up with the months the tenancy will not use.
SCHEDULED_KINDS = (
    ChargeKind.RENT,
    ChargeKind.NNN,
    ChargeKind.RESPONSIBILITY,
)


class Direction(models.TextChoices):
    """Which way an entry moves the balance."""

    INCREASE = "INCREASE", "Increases what is owed"
    DECREASE = "DECREASE", "Reduces what is owed"


class ChargeState(models.TextChoices):
    """Derived, never stored: see ``apps.ledger.services.build_ledger``."""

    UNPAID = "UNPAID", "Unpaid"
    PARTIAL = "PARTIAL", "Partly paid"
    PENDING = "PENDING", "Payment pending"
    PAID = "PAID", "Paid"
    OVERDUE = "OVERDUE", "Overdue"
    ADJUSTMENT = "ADJUSTMENT", "Adjustment"


class PaymentKind(models.TextChoices):
    RECEIVED = "RECEIVED", "Payment received"
    REVERSAL = "REVERSAL", "Reversal"


class PaymentStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    CLEARED = "CLEARED", "Cleared"
    VOID = "VOID", "Void"


class PaymentMethod(models.TextChoices):
    ACH = "ACH", "ACH transfer"
    CARD = "CARD", "Card"
    CHECK = "CHECK", "Check"
    CASH = "CASH", "Cash"
    OTHER = "OTHER", "Other"


def _refuse_on_a_draft(entry):
    """A draft lease has no ledger: its rent and term can still change.

    Takes the entry rather than the lease because a model form's instance has no
    lease until the view supplies one, and reading it would raise.
    """
    if entry.lease_id is None:
        return
    if entry.lease.status == LeaseStatus.DRAFT:
        raise ValidationError(
            "A draft lease has no ledger yet: its terms can still change. Activate the lease first."
        )


class ChargeQuerySet(models.QuerySet):
    def for_lease(self, lease):
        return self.filter(lease=lease)

    def rent(self):
        return self.filter(kind=ChargeKind.RENT)

    def positive(self):
        """Charges that add to the balance — the ones a payment can settle."""
        return self.exclude(direction=Direction.DECREASE)


class Charge(models.Model):
    """Something a tenancy was charged for."""

    #: Fields frozen once written. ``kind`` of ADJUSTMENT entries is included
    #: because changing it would change history's meaning.
    FROZEN_FIELDS = (
        "lease_id",
        "kind",
        "direction",
        "description",
        "amount",
        "due_date",
        "aging_unknown",
        "adjusts_id",
        "responsibility_id",
        "post_tenancy_reason",
        "lease_clause",
    )

    lease = models.ForeignKey(Lease, on_delete=models.PROTECT, related_name="charges")
    kind = models.CharField(max_length=16, choices=ChargeKind.choices, default=ChargeKind.MANUAL)
    direction = models.CharField(
        max_length=8, choices=Direction.choices, default=Direction.INCREASE
    )
    description = models.CharField(max_length=200)
    amount = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(MINIMUM_AMOUNT)]
    )
    due_date = models.DateField()
    aging_unknown = models.BooleanField(default=False, editable=False)
    #: The property responsibility this charge came from, for the bills a landlord
    #: passes to a unit (E2). Null for rent, NNN and one-off charges.
    responsibility = models.ForeignKey(
        "responsibilities.PropertyResponsibility",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="charges",
    )
    #: The entry this one corrects. Required when an adjustment reduces a charge,
    #: because "which charge?" is the first question anyone will ask.
    adjusts = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="adjustments",
    )
    reason = models.CharField(
        max_length=200,
        blank=True,
        help_text="Why this entry exists. Required for adjustments.",
    )
    #: The just cause of a post-tenancy charge (E6). Empty on every other kind.
    post_tenancy_reason = models.CharField(
        max_length=20,
        choices=PostTenancyReason.choices,
        blank=True,
        help_text="What a post-tenancy charge is for. Required on that kind.",
    )
    lease_clause = models.CharField(
        max_length=200,
        blank=True,
        help_text="The lease clause a post-tenancy charge rests on. Required on that kind.",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="charges_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    objects = ChargeQuerySet.as_manager()

    class Meta:
        ordering = ("due_date", "pk")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gte=MINIMUM_AMOUNT),
                name="charge_amount_is_at_least_a_cent",
            ),
            # Rent and manual charges only ever add to what is owed. An
            # adjustment is the one entry that may reduce it.
            models.CheckConstraint(
                condition=models.Q(kind__in=[ChargeKind.ADJUSTMENT, ChargeKind.OPENING])
                | models.Q(direction=Direction.INCREASE),
                name="only_adjustments_reduce_a_charge",
            ),
            # Makes rent generation idempotent in the database rather than in the
            # hope that nobody clicks twice.
            models.UniqueConstraint(
                fields=["lease", "due_date"],
                condition=models.Q(kind=ChargeKind.RENT),
                name="one_rent_charge_per_month",
            ),
            # The same rule for a triple-net lease's NNN amount (E1).
            models.UniqueConstraint(
                fields=["lease", "due_date"],
                condition=models.Q(kind=ChargeKind.NNN),
                name="one_nnn_charge_per_month",
            ),
            # And for each responsibility: one water charge a month, not two (E2).
            models.UniqueConstraint(
                fields=["lease", "responsibility", "due_date"],
                condition=models.Q(kind=ChargeKind.RESPONSIBILITY),
                name="one_responsibility_charge_per_month",
            ),
        ]
        indexes = [
            models.Index(fields=["lease", "due_date"], name="charge_lease_due"),
            models.Index(fields=["kind", "due_date"], name="charge_kind_due"),
        ]

    def __str__(self) -> str:
        return f"{self.description} {self.amount} due {self.due_date}"

    def save(self, *args, **kwargs):
        if self.pk is not None:
            stored = type(self).objects.filter(pk=self.pk).values(*self.FROZEN_FIELDS).first()
            if stored is not None:
                changed = [
                    field for field in self.FROZEN_FIELDS if stored[field] != getattr(self, field)
                ]
                if changed:
                    raise ValidationError(
                        "Ledger entries are never edited. Reverse it, or add an adjustment "
                        "that says what was wrong."
                    )
        self.clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(
            "Charges are never deleted. An adjustment of the right amount is the correction."
        )

    def clean(self):
        super().clean()
        _refuse_on_a_draft(self)
        if self.kind == ChargeKind.RESPONSIBILITY and self.responsibility is None:
            raise ValidationError(
                {"responsibility": "A responsibility charge has to say which cost it comes from."}
            )
        if self.kind == ChargeKind.ADJUSTMENT:
            if not self.reason:
                raise ValidationError({"reason": "An adjustment needs a reason."})
            if self.direction == Direction.DECREASE and self.adjusts is None:
                raise ValidationError({"adjusts": "Say which charge this adjustment reduces."})
        elif self.adjusts is not None:
            raise ValidationError({"adjusts": "Only an adjustment corrects another charge."})
        if self.kind == ChargeKind.POST_TENANCY:
            if not self.post_tenancy_reason:
                raise ValidationError(
                    {"post_tenancy_reason": "Say what this post-tenancy charge is for."}
                )
            if not self.lease_clause:
                raise ValidationError(
                    {"lease_clause": "Quote the lease clause this charge rests on."}
                )
        elif self.post_tenancy_reason or self.lease_clause:
            raise ValidationError(
                "Only a post-tenancy charge carries a reason code and a lease clause."
            )
        if self.amount is not None and self.amount < MINIMUM_AMOUNT:
            raise ValidationError({"amount": "An amount must be at least one cent."})

    @property
    def balance_effect(self) -> Decimal:
        """What this entry does to the balance: positive means more is owed."""
        if self.direction == Direction.DECREASE:
            return -self.amount
        return self.amount

    @property
    def is_reduction(self) -> bool:
        return self.direction == Direction.DECREASE


class ChargeEvidence(models.Model):
    """A document that supports a post-tenancy charge (E6).

    Append-only, for the same reason the charges are: a disputed deduction is argued from
    what was filed at the time, so the link is added and never edited or removed. A charge
    whose evidence was wrong is reversed, and the reversal carries its own reason.
    """

    charge = models.ForeignKey(Charge, on_delete=models.PROTECT, related_name="evidence")
    document = models.ForeignKey("documents.Document", on_delete=models.PROTECT, related_name="+")
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("pk",)
        verbose_name = "charge evidence"
        verbose_name_plural = "charge evidence"
        constraints = [
            models.UniqueConstraint(
                fields=["charge", "document"], name="charge_evidence_filed_once"
            )
        ]

    def __str__(self) -> str:
        return f"Evidence for charge {self.charge_id}: {self.document_id}"

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise ValidationError(
                "Charge evidence is never edited. File the document that supersedes it."
            )
        if ChargeEvidence.objects.filter(
            charge_id=self.charge_id, document_id=self.document_id
        ).exists():
            raise ValidationError("That document is already filed as evidence for this charge.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Charge evidence is never deleted. Reverse the charge instead.")


class PaymentQuerySet(models.QuerySet):
    def for_lease(self, lease):
        return self.filter(lease=lease)

    def effective(self):
        """Money that counts: cleared, received, and not since reversed."""
        reversed_ids = self.model.objects.filter(reverses__isnull=False).values("reverses_id")
        return self.filter(kind=PaymentKind.RECEIVED, status=PaymentStatus.CLEARED).exclude(
            pk__in=reversed_ids
        )


class Payment(models.Model):
    """Money in, or the reversal of money in."""

    FROZEN_FIELDS = (
        "lease_id",
        "kind",
        "amount",
        "payment_date",
        "method",
        "external_reference",
        "reverses_id",
    )

    lease = models.ForeignKey(Lease, on_delete=models.PROTECT, related_name="payments")
    kind = models.CharField(
        max_length=16, choices=PaymentKind.choices, default=PaymentKind.RECEIVED
    )
    amount = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(MINIMUM_AMOUNT)]
    )
    payment_date = models.DateField()
    method = models.CharField(
        max_length=16, choices=PaymentMethod.choices, default=PaymentMethod.ACH
    )
    status = models.CharField(
        max_length=16, choices=PaymentStatus.choices, default=PaymentStatus.CLEARED
    )
    external_reference = models.CharField(
        max_length=100,
        blank=True,
        help_text="The bank or processor reference, or a check number.",
    )
    notes = models.TextField(blank=True)
    #: The payment this row reverses. OneToOne: a payment is reversed once.
    reverses = models.OneToOneField(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reversal",
    )
    reason = models.CharField(max_length=200, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payments_recorded",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    objects = PaymentQuerySet.as_manager()

    class Meta:
        ordering = ("payment_date", "pk")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gte=MINIMUM_AMOUNT),
                name="payment_amount_is_at_least_a_cent",
            ),
            models.CheckConstraint(
                condition=models.Q(kind=PaymentKind.RECEIVED, reverses__isnull=True)
                | models.Q(kind=PaymentKind.REVERSAL, reverses__isnull=False),
                name="a_reversal_references_the_payment_it_reverses",
            ),
        ]
        indexes = [
            models.Index(fields=["lease", "payment_date"], name="payment_lease_date"),
            models.Index(fields=["status", "payment_date"], name="payment_status_date"),
        ]

    def __str__(self) -> str:
        return f"{self.get_kind_display()} {self.amount} on {self.payment_date}"

    def save(self, *args, **kwargs):
        if self.pk is not None:
            stored = (
                type(self).objects.filter(pk=self.pk).values(*self.FROZEN_FIELDS, "status").first()
            )
            if stored is not None:
                changed = [
                    field for field in self.FROZEN_FIELDS if stored[field] != getattr(self, field)
                ]
                if changed:
                    raise ValidationError(
                        "Payments are never edited. Reverse it, or record the correction as a "
                        "new payment."
                    )
                # The one permitted change is the pending lifecycle: money that
                # was expected either arrives or turns out never to have existed.
                if stored["status"] != self.status and not (
                    stored["status"] == PaymentStatus.PENDING
                    and self.status in (PaymentStatus.CLEARED, PaymentStatus.VOID)
                ):
                    raise ValidationError(
                        "A payment's status only moves from pending to cleared or void. A "
                        "cleared payment is corrected with a reversal."
                    )
        self.clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(
            "Payments are never deleted. Reverse it, so the correction is visible."
        )

    def clean(self):
        super().clean()
        _refuse_on_a_draft(self)
        if self.kind == PaymentKind.REVERSAL:
            if self.reverses is None:
                raise ValidationError(
                    {"reverses": "A reversal must say which payment it reverses."}
                )
            if not self.reason:
                raise ValidationError({"reason": "A reversal needs a reason."})
            if self.status != PaymentStatus.CLEARED:
                raise ValidationError(
                    {"status": "A reversal is an accounting fact; it is never pending."}
                )
        elif self.reverses is not None:
            raise ValidationError({"reverses": "Only a reversal references another payment."})
        if self.amount is not None and self.amount < MINIMUM_AMOUNT:
            raise ValidationError({"amount": "An amount must be at least one cent."})

    @property
    def balance_effect(self) -> Decimal:
        """What this entry does to the balance: negative means less is owed."""
        return self.amount if self.kind == PaymentKind.REVERSAL else -self.amount

    @property
    def is_reversal(self) -> bool:
        return self.kind == PaymentKind.REVERSAL

    @property
    def counts_toward_balance(self) -> bool:
        return self.kind == PaymentKind.RECEIVED and self.status == PaymentStatus.CLEARED

    @property
    def is_overdue_candidate(self) -> bool:
        """True when this payment is still expected but its date has passed."""
        return self.status == PaymentStatus.PENDING and self.payment_date < timezone.localdate()

    def is_reversed(self) -> bool:
        """Whether a reversal row exists for this payment.

        A method rather than a property because the ledger page answers it for
        every payment at once; calling this per row would be a query per row.
        """
        if self.pk is None:
            return False
        return type(self).objects.filter(reverses_id=self.pk).exists()


# --- security deposits ------------------------------------------------------
# A deposit is the tenant's money held until move-out: not AR, not a credit, and
# never inferred from the lease term. The register is append-only; its derived
# held balance is what RHP is holding (ADR-028 D5).


class DepositKind(models.TextChoices):
    RECEIVED = "RECEIVED", "Received and held"
    RETURNED = "RETURNED", "Returned to the tenant"
    WITHHELD = "WITHHELD", "Retained (deducted)"
    NOT_COLLECTED = "NOT_COLLECTED", "No deposit was collected"


class DepositEntry(ImmutableCutoverRecord):
    """One deposit fact: money held, returned, retained, or explicitly not collected."""

    lease = models.ForeignKey(Lease, on_delete=models.PROTECT, related_name="deposit_entries")
    kind = models.CharField(max_length=16, choices=DepositKind.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    date = models.DateField()
    method = models.CharField(max_length=16, choices=PaymentMethod.choices, blank=True)
    reference = models.CharField(max_length=255, blank=True)
    #: Required for a withholding (what it is for) and for "not collected" (why).
    reason = models.CharField(max_length=500, blank=True)
    evidence = models.ForeignKey(
        "documents.Document",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("date", "pk")
        verbose_name = "security deposit entry"
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(kind="NOT_COLLECTED", amount=0)
                    | (~models.Q(kind="NOT_COLLECTED") & models.Q(amount__gte=MINIMUM_AMOUNT))
                ),
                name="deposit_amount_by_kind",
            ),
        ]

    def __str__(self):
        return f"{self.get_kind_display()}: {self.amount} (lease {self.lease_id})"

    def clean(self):
        super().clean()
        if self.kind in (DepositKind.WITHHELD, DepositKind.NOT_COLLECTED) and not self.reason:
            raise ValidationError(
                {"reason": "Say what the money was retained for, or why none was collected."}
            )
