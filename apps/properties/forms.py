"""Forms for the portfolio screens."""

from decimal import Decimal

from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db.models import Q

from apps.common.forms import StyledForm, StyledModelForm
from apps.common.images import validate_image_upload
from apps.documents.forms import DocumentForm
from apps.properties.constants import PropertyType
from apps.properties.locations import parse_coordinates
from apps.properties.models import Amenity, NnnDocumentKind, Property, Unit


class PropertyDeleteConfirmationForm(StyledForm):
    confirmation = forms.CharField(
        label='Type "confirm delete" to permanently delete this property'
    )

    def clean_confirmation(self):
        value = self.cleaned_data["confirmation"]
        if value != "confirm delete":
            raise ValidationError('Type "confirm delete" exactly to continue.')
        return value


class PropertyForm(StyledModelForm):
    """Property details, its map pin, and its banner photo."""

    coordinates = forms.CharField(
        required=False,
        label="Google Maps link or coordinates",
        help_text=(
            "Paste a Google Maps link that contains the pin, or a pair such as "
            "45.5231, -122.6765. Leave blank to remove the pin."
        ),
    )

    class Meta:
        model = Property
        fields = [
            "name",
            "property_type",
            "street",
            "city",
            "state",
            "postal_code",
            "rentable_square_feet",
            "amenities",
            "cam_rate_per_sqft",
            "notes",
            "banner_image",
            "is_active",
        ]
        labels = {
            "is_active": "In service",
            "banner_image": "Banner photo",
            "cam_rate_per_sqft": "CAM rate per rentable sq ft ($)",
            "rentable_square_feet": "Total rentable square feet",
            "amenities": "Building amenities",
        }
        widgets = {"banner_image": forms.FileInput()}
        help_texts = {
            "rentable_square_feet": (
                "The whole building's rentable area. Units may add up to less than this; "
                "the remainder stays with RHP as storage, common area or future space."
            ),
            "cam_rate_per_sqft": (
                "Optional dollar rate for common-area maintenance. This is not the building's "
                "total area."
            ),
            "amenities": "Hold Ctrl (or Cmd) to choose more than one.",
            "is_active": "Uncheck to retire the property without losing its history.",
            "banner_image": (
                "JPEG, PNG, or WebP. A new photo replaces the current banner when you save."
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        offered = Amenity.objects.filter(is_active=True)
        if self.instance.pk:
            offered = Amenity.objects.filter(
                Q(is_active=True) | Q(pk__in=self.instance.amenities.values("pk"))
            )
        self.fields["amenities"].queryset = offered.order_by("name")
        self.fields["amenities"].help_text = "Hold Ctrl (or Cmd) to choose more than one."
        if self.instance.pk and self.instance.has_map_pin:
            self.fields[
                "coordinates"
            ].initial = f"{self.instance.latitude}, {self.instance.longitude}"

    def clean_name(self) -> str:
        name = " ".join(self.cleaned_data["name"].split())
        # Same rule as the database constraint, with a message a person can read.
        clash = Property.objects.filter(name__iexact=name)
        if self.instance.pk:
            clash = clash.exclude(pk=self.instance.pk)
        if clash.exists():
            raise ValidationError("A property with that name already exists.")
        return name

    def clean_city(self) -> str:
        return " ".join(self.cleaned_data["city"].split())

    def clean_rentable_square_feet(self):
        total = self.cleaned_data.get("rentable_square_feet")
        if total is None:
            return total
        units = self.instance.units.all() if self.instance.pk else []
        unit_total = sum(unit.square_feet or 0 for unit in units)
        if total < unit_total:
            raise ValidationError(
                f"The units already claim {unit_total:,} sq ft, so the property total "
                "cannot be less than that."
            )
        return total

    def clean_banner_image(self):
        return validate_image_upload(
            self.cleaned_data.get("banner_image"),
            max_bytes=settings.RHP_MAX_UPLOAD_MB * 1024 * 1024,
        )

    def clean_property_type(self) -> str:
        """Refuse to strand residential detail under a commercial designation.

        Turning a property commercial while its units still record bedrooms or
        bathrooms would leave data the screens then call "not applicable" — so it
        is refused, with the units named, rather than silently cleared.
        """
        property_type = self.cleaned_data["property_type"]
        if (
            self.instance.pk
            and property_type == PropertyType.COMMERCIAL
            and not self.instance.is_commercial
        ):
            furnished = self.instance.units.filter(
                Q(bedrooms__isnull=False) | Q(bathrooms__isnull=False)
            )
            if furnished.exists():
                names = ", ".join(unit.identifier for unit in furnished[:5])
                more = "" if furnished.count() <= 5 else f" and {furnished.count() - 5} more"
                raise ValidationError(
                    f"{self.instance.name} has units with bedrooms or bathrooms recorded "
                    f"({names}{more}). Clear those first, then set the property to commercial."
                )
        return property_type

    def clean(self):
        cleaned = super().clean()

        try:
            cleaned["coordinates"] = parse_coordinates(cleaned.get("coordinates", ""))
        except ValidationError as error:
            self.add_error("coordinates", error)

        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.latitude, instance.longitude = self.cleaned_data.get("coordinates") or (None, None)
        if commit:
            instance.save()
            self.save_m2m()
        return instance


class UnitForm(StyledModelForm):
    remove_photo = forms.BooleanField(required=False, label="Remove the current unit photo")

    class Meta:
        model = Unit
        fields = [
            "property",
            "identifier",
            "square_feet",
            "bedrooms",
            "bathrooms",
            "amenities",
            "photo",
            "is_active",
        ]
        labels = {"is_active": "In service"}
        widgets = {"photo": forms.FileInput()}
        help_texts = {
            "square_feet": "Required; NNN and recovery allocations use the unit's rentable area.",
            "is_active": "Uncheck for a unit that is out of service.",
            "bedrooms": "Residential properties only.",
            "bathrooms": "Residential properties only. Half baths are allowed, for example 1.5.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["square_feet"].required = True
        # Only in-service properties can take new units - but a unit already on a
        # retired property keeps that property selectable, otherwise saving the
        # form would silently move it somewhere else.
        properties = Property.objects.filter(is_active=True)
        if self.instance.pk:
            properties = Property.objects.filter(
                Q(is_active=True) | Q(pk=self.instance.property_id)
            )
        self.fields["property"].queryset = properties.order_by("name")
        self.fields["property"].empty_label = "Select a property"
        property_id = (
            self.instance.property_id
            if self.instance.pk
            else self.data.get("property") or self.initial.get("property")
        )
        property_obj = next((p for p in properties if str(p.pk) == str(property_id)), None)
        self.commercial_building = bool(property_obj and property_obj.is_commercial)

        # Retired amenities stay on the units that have them, but are no longer
        # offered; a unit being edited keeps any it already has selectable.
        offered = Amenity.objects.filter(is_active=True)
        if self.instance.pk:
            offered = Amenity.objects.filter(
                Q(is_active=True) | Q(pk__in=self.instance.amenities.values("pk"))
            )
        self.fields["amenities"].queryset = offered.order_by("name")
        self.fields["amenities"].label = "Amenities"
        self.fields[
            "photo"
        ].help_text = "JPEG, PNG, or WebP. A new upload replaces the current photo."
        if not self.instance.pk:
            self.fields.pop("remove_photo")

    def clean_photo(self):
        return validate_image_upload(
            self.cleaned_data.get("photo"), max_bytes=settings.RHP_MAX_UPLOAD_MB * 1024 * 1024
        )

    def save(self, commit=True):
        instance = super().save(commit=False)
        if self.cleaned_data.get("remove_photo"):
            instance.photo = None
        if commit:
            instance.save()
            self.save_m2m()
        return instance

    def clean_identifier(self) -> str:
        identifier = " ".join(self.cleaned_data["identifier"].split())
        if not identifier:
            raise ValidationError("Enter a unit identifier.")
        return identifier

    def clean(self):
        cleaned = super().clean()

        property_ = cleaned.get("property")
        if cleaned.get("remove_photo") and self.files.get("photo"):
            self.add_error(
                "remove_photo", "Choose a new photo or remove the current photo, not both."
            )
        identifier = cleaned.get("identifier")
        if property_ and identifier:
            clash = Unit.objects.filter(property=property_, identifier=identifier)
            if self.instance.pk:
                clash = clash.exclude(pk=self.instance.pk)
            if clash.exists():
                self.add_error("identifier", "That identifier is already used at this property.")

        # Bedrooms and bathrooms describe residential space, so they are not
        # meaningful in a commercial property. Enforced here rather than by hiding
        # the inputs, so the rule holds whatever the browser sends — and checked
        # against the *submitted* property, so moving a unit into a commercial
        # building is refused rather than quietly saved.
        if (
            property_
            and property_.is_commercial
            and (cleaned.get("bedrooms") is not None or cleaned.get("bathrooms") is not None)
        ):
            self.add_error(
                None,
                f"{property_.name} is a commercial property, so bedrooms and bathrooms are "
                "not recorded for its units. Leave them blank.",
            )
        area = cleaned.get("square_feet")
        if property_ and property_.rentable_square_feet and area:
            siblings = property_.units.exclude(pk=self.instance.pk)
            claimed = sum(unit.square_feet or 0 for unit in siblings)
            if claimed + area > property_.rentable_square_feet:
                self.add_error(
                    "square_feet",
                    f"{property_.name} has only {property_.rentable_square_feet:,} sq ft "
                    f"rentable; its other units already claim {claimed:,} sq ft.",
                )
        return cleaned


class PropertyNnnPeriodForm(StyledForm):
    """Name the NNN year; the December–November dates are derived, never typed."""

    property = forms.ModelChoiceField(queryset=Property.objects.none(), label="Property")
    nnn_year = forms.IntegerField(
        label="NNN year",
        min_value=2000,
        max_value=2100,
        help_text="The period runs December 1 to November 30 of the following year.",
    )
    property_tax = forms.DecimalField(
        label="Property tax", max_digits=12, decimal_places=2, min_value=Decimal("0.00")
    )
    insurance = forms.DecimalField(
        label="Insurance", max_digits=12, decimal_places=2, min_value=Decimal("0.00")
    )
    cam_maintenance = forms.DecimalField(
        label="CAM / maintenance", max_digits=12, decimal_places=2, min_value=Decimal("0.00")
    )
    note = forms.CharField(
        label="Note",
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from django.utils import timezone

        self.fields["property"].queryset = Property.objects.active().order_by("name")
        if not self.is_bound:
            self.fields["nnn_year"].initial = timezone.localdate().year


class NnnSourceDocumentForm(DocumentForm):
    """Upload a staff-only source document and classify it for the worksheet."""

    kind = forms.ChoiceField(choices=NnnDocumentKind.choices, label="Source type")

    def __init__(self, *args, period, **kwargs):
        self.period = period
        super().__init__(*args, property=period.property, **kwargs)
        self.fields["tenant_visible"].initial = False
        self.fields["tenant_visible"].disabled = True
