"""Portfolio models: the properties RHP manages and their units.

Phase 2 models the portfolio itself. Occupancy, vacancy, and rent are properties
of a *lease*, so they arrive with Phase 3 - the screens say so explicitly rather
than showing a zero that looks like real data.
"""

import builtins
from datetime import timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models.functions import Lower
from django.urls import reverse
from django.utils.functional import cached_property

from apps.properties.constants import (  # noqa: F401 - USState re-exported
    ZIP_CODE_VALIDATOR,
    PropertyType,
    USState,
)


def property_banner_path(instance, filename: str) -> str:
    """Randomised storage path for a banner.

    Never the client's filename: uploads are stored under a generated name so a
    crafted name cannot influence where a file lands (docs/security.md).
    """
    suffix = Path(filename).suffix.lower()
    if len(suffix) > 10 or not suffix.isascii():
        suffix = ""
    return f"property_banners/{uuid4().hex}{suffix}"


def unit_photo_path(instance, filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    if len(suffix) > 10 or not suffix.isascii():
        suffix = ""
    return f"unit_photos/{uuid4().hex}{suffix}"


class PropertyQuerySet(models.QuerySet):
    """Query helpers the later phases reuse (leases, documents, maintenance)."""

    def active(self):
        return self.filter(is_active=True)


class Property(models.Model):
    """A building RHP manages, with one or more units."""

    name = models.CharField(
        max_length=120,
        help_text="How staff refer to it, for example 'Maple Street Duplex'.",
    )
    street = models.CharField("street address", max_length=200)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=2, choices=USState.choices)
    postal_code = models.CharField("ZIP code", max_length=10, validators=[ZIP_CODE_VALIDATOR])
    rentable_square_feet = models.PositiveIntegerField(
        "total rentable square feet",
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(10_000_000)],
        help_text=(
            "The whole building's rentable area. Units may claim less than this; the "
            "unclaimed remainder stays with RHP."
        ),
    )
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        help_text="Inactive properties stay in history but drop out of pickers.",
    )
    # The designation belongs to the building, not to each unit: a property is
    # residential or commercial, and its units inherit that (ADR-006 revision).
    property_type = models.CharField(
        max_length=16,
        choices=PropertyType.choices,
        default=PropertyType.RESIDENTIAL,
        db_index=True,
        help_text="Bedrooms and bathrooms are only recorded for units in a residential property.",
    )
    notes = models.TextField(blank=True)
    amenities = models.ManyToManyField(
        "properties.Amenity",
        blank=True,
        related_name="properties",
        help_text="Building-level amenities such as 3-phase power, heating or parking.",
    )
    # The CAM rate the lease quotes: a charge per square foot, folded into base
    # rent rather than charged to the tenant (E2).
    cam_rate_per_sqft = models.DecimalField(
        "CAM rate per square foot",
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))],
        help_text="Optional. Common area maintenance per square foot, for reference.",
    )
    # Stored measurement, not a float: six decimals is about 11 cm.
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    banner_image = models.ImageField(upload_to=property_banner_path, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = PropertyQuerySet.as_manager()

    class Meta:
        verbose_name_plural = "properties"
        ordering = ("name",)
        constraints = [
            # Case-insensitive: "Maple St" and "maple st" are the same building
            # as far as staff are concerned, and a duplicate would split records.
            models.UniqueConstraint(Lower("name"), name="property_name_ci_unique"),
        ]

    def __str__(self) -> str:
        return self.name

    @property
    def address_line(self) -> str:
        return f"{self.street}, {self.city}, {self.state} {self.postal_code}"

    @property
    def has_map_pin(self) -> bool:
        return self.latitude is not None and self.longitude is not None

    @property
    def has_banner(self) -> bool:
        return bool(self.banner_image)

    @property
    def banner_url(self) -> str:
        """Private endpoint with a new cache key whenever the stored photo changes."""
        if not self.banner_image:
            return ""
        version = sha256(self.banner_image.name.encode()).hexdigest()[:16]
        return reverse("portfolio:property-banner", args=[self.pk]) + f"?v={version}"

    @property
    def is_commercial(self) -> bool:
        return self.property_type == PropertyType.COMMERCIAL

    @property
    def is_residential(self) -> bool:
        return self.property_type == PropertyType.RESIDENTIAL

    # --- Size, for dividing a property's bills between its units (E2) --------

    @property
    def unit_square_feet_total(self) -> int:
        """Every recorded unit size added up."""
        return sum(unit.square_feet or 0 for unit in self.units.all())

    @property
    def total_square_feet(self) -> int | None:
        """The property's total rentable area, with a legacy unit-sum fallback."""
        return self.rentable_square_feet or self.unit_square_feet_total or None

    @property
    def unassigned_square_feet(self) -> int:
        """Building area not claimed by a unit: storage, common area or future space."""
        if self.rentable_square_feet is None:
            return 0
        return max(self.rentable_square_feet - self.unit_square_feet_total, 0)

    def has_amenity(self, name: str) -> bool:
        """Whether this building records the named amenity (case-insensitive)."""
        wanted = name.casefold()
        return any(amenity.name.casefold() == wanted for amenity in self.amenities.all())

    @property
    def has_loading_bay(self) -> bool:
        return self.has_amenity("Loading bay")

    @property
    def has_three_phase_power(self) -> bool:
        return self.has_amenity("3-phase power")

    @property
    def cam_rate(self) -> Decimal | None:
        return self.cam_rate_per_sqft


class Amenity(models.Model):
    """Something a unit offers, chosen from a list staff maintain.

    A row rather than a fixed choice list so an amenity can be added or renamed
    without a code change. Amenities in use are **retired** (``is_active``),
    never deleted: deleting one would quietly change every unit that had it.
    """

    name = models.CharField(max_length=60, unique=True)
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        help_text="Retired amenities stay on the units that have them but leave the picker.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "amenities"
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name


class UnitQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)


class Unit(models.Model):
    """A rentable unit inside a property."""

    property = models.ForeignKey(
        Property,
        # PROTECT, not CASCADE: deleting a property must never silently take its
        # units (and later its lease history) with it. Deactivate instead.
        on_delete=models.PROTECT,
        related_name="units",
    )
    photo = models.ImageField(upload_to=unit_photo_path, blank=True, null=True)
    identifier = models.CharField(
        max_length=32,
        help_text="Label used inside the property, for example '1', 'A', or 'Rear'.",
    )
    square_feet = models.PositiveIntegerField(
        "square feet",
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(1_000_000)],
        help_text="Optional. Leave blank when the size is not known.",
    )
    amenities = models.ManyToManyField(
        Amenity,
        blank=True,
        related_name="units",
        help_text="Hold Ctrl (or Cmd) to choose more than one.",
    )
    bedrooms = models.PositiveSmallIntegerField(null=True, blank=True)
    bathrooms = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        null=True,
        blank=True,
        help_text="Half baths are allowed, for example 1.5.",
    )
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        help_text="Out-of-service units stay in history but drop out of pickers.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UnitQuerySet.as_manager()

    class Meta:
        ordering = ("property__name", "identifier")
        constraints = [
            models.UniqueConstraint(
                fields=["property", "identifier"],
                name="unit_identifier_per_property",
            ),
        ]

    def __str__(self) -> str:
        return self.label

    # cached_property, not @property: the `property` field above shadows the
    # builtin decorator inside this class body.
    @cached_property
    def display_name(self) -> str:
        """The unit's own name. The property is shown separately, see ``label``."""
        return self.identifier

    @cached_property
    def label(self) -> str:
        """Single-line label: the unit first, then its property."""
        return f"{self.identifier} - {self.property.name}"

    @cached_property
    def is_commercial(self) -> bool:
        """A unit is commercial because its building is (ADR-006 revision)."""
        return self.property.is_commercial

    @cached_property
    def share_of_property(self) -> Decimal | None:
        """This unit's share of the property's size, as a percentage (E2).

        The basis for dividing a property's bills between its units. ``None`` when
        no unit in the property records a size, so a screen says "split evenly"
        rather than pretending to know.
        """
        total = self.property.total_square_feet
        if not total or not self.square_feet:
            return None
        share = (Decimal(self.square_feet) / Decimal(total)) * Decimal("100")
        return share.quantize(Decimal("0.01"))

    # --- Occupancy --------------------------------------------------------
    # The definition lives in apps.leases (LeaseQuerySet.current): a unit is
    # occupied while an active lease's term covers today. These helpers read that
    # through the reverse relation, so there is one definition and no import
    # cycle between the two apps.

    @cached_property
    def current_lease(self):
        """The lease occupying this unit today, if any."""
        return self.leases.current().first()

    @cached_property
    def occupants(self):
        """The people on the current lease. Prefetch ``lease_tenants__tenant``."""
        lease = self.current_lease
        if lease is None:
            return []
        return [link.tenant for link in lease.lease_tenants.select_related("tenant")]

    @cached_property
    def is_vacant(self) -> bool:
        """In service, with nobody currently on a lease."""
        return self.is_active and self.current_lease is None

    @cached_property
    def is_occupied(self) -> bool:
        """In service, with a current tenancy.

        A unit that is out of service is a third state: its tenancy stays in the
        records (see ``current_lease``), but it counts as neither occupied nor
        vacant, because it cannot be rented.
        """
        return self.is_active and self.current_lease is not None


class NnnRecipient(models.TextChoices):
    TENANT = "TENANT", "Tenant"
    RHP = "RHP", "RHP"


class NnnDocumentKind(models.TextChoices):
    TAX = "TAX", "Property tax"
    INSURANCE = "INSURANCE", "Insurance"
    MAINTENANCE = "MAINTENANCE", "CAM / maintenance"
    OTHER = "OTHER", "Other support"


class PropertyNnnPeriod(models.Model):
    """One property's annual NNN worksheet: taxes, insurance and CAM/maintenance."""

    property = models.ForeignKey(
        Property,
        on_delete=models.PROTECT,
        related_name="nnn_periods",
    )
    period_start = models.DateField(help_text="December 1 of the NNN year.")
    period_end = models.DateField(help_text="November 30 of the following year.")
    property_tax = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    insurance = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    cam_maintenance = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    note = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="nnn_periods_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="nnn_periods_generated",
    )
    generated_at = models.DateTimeField(null=True, blank=True)
    #: Frozen at generation so later property/unit area edits cannot rewrite history.
    total_square_feet = models.PositiveIntegerField(null=True, blank=True)
    unassigned_square_feet = models.PositiveIntegerField(null=True, blank=True)
    rhp_monthly = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    carried_from = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="carried_periods",
        help_text="The previous worksheet this one was carried forward from.",
    )

    class Meta:
        ordering = ("-period_start", "property__name")
        constraints = [
            models.UniqueConstraint(
                fields=["property", "period_start"], name="one_nnn_period_per_property_start"
            )
        ]

    def __str__(self):
        return f"NNN {self.property.name} {self.period_start:%Y-%m}"

    @builtins.property
    def total(self) -> Decimal:
        return self.property_tax + self.insurance + self.cam_maintenance

    @builtins.property
    def monthly_total(self) -> Decimal:
        return (self.total / Decimal("12")).quantize(Decimal("0.01"))

    def clean(self):
        super().clean()
        if self.period_start.month != 12 or self.period_start.day != 1:
            raise ValidationError({"period_start": "An NNN period starts on December 1."})
        expected_end = self.period_start + timedelta(days=365)
        while expected_end.month != 11 or expected_end.day != 30:
            expected_end -= timedelta(days=1)
        if self.period_end != expected_end:
            raise ValidationError({"period_end": "The period must end on November 30."})
        for field in ("property_tax", "insurance", "cam_maintenance"):
            if getattr(self, field) is not None and getattr(self, field) < 0:
                raise ValidationError({field: "An NNN component cannot be negative."})


class PropertyNnnShare(models.Model):
    """The generated allocation of one NNN period to one unit."""

    period = models.ForeignKey(PropertyNnnPeriod, on_delete=models.CASCADE, related_name="shares")
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="nnn_shares")
    lease = models.ForeignKey(
        "leases.Lease",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="nnn_shares",
    )
    square_feet = models.PositiveIntegerField()
    share_percent = models.DecimalField(max_digits=7, decimal_places=4)
    annual_amount = models.DecimalField(max_digits=12, decimal_places=2)
    monthly_amount = models.DecimalField(max_digits=12, decimal_places=2)
    recipient = models.CharField(max_length=8, choices=NnnRecipient.choices)

    class Meta:
        ordering = ("period", "unit__identifier")
        constraints = [
            models.UniqueConstraint(fields=["period", "unit"], name="one_nnn_share_per_unit")
        ]

    def __str__(self):
        return f"{self.unit.identifier} NNN share {self.monthly_amount}"


class PropertyNnnDocument(models.Model):
    period = models.ForeignKey(
        PropertyNnnPeriod, on_delete=models.CASCADE, related_name="documents"
    )
    document = models.ForeignKey(
        "documents.Document", on_delete=models.PROTECT, related_name="nnn_periods"
    )
    kind = models.CharField(max_length=16, choices=NnnDocumentKind.choices)

    class Meta:
        ordering = ("period", "kind", "pk")
        constraints = [
            models.UniqueConstraint(
                fields=["period", "document"], name="one_nnn_document_per_period"
            )
        ]

    def __str__(self):
        return f"NNN document {self.document_id}"
