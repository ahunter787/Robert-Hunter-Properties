"""One set of rules for every image RHP accepts.

Property banners, lease scans and tenant photos are all uploads of the same kind,
so the size, type and pixel limits live here rather than being restated in each
form — a rule written three times is a rule that will disagree with itself
(docs/security.md). The decoded image format is authoritative; browser MIME
types and filenames vary between iOS Safari and other clients.
"""

from pathlib import Path

from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

#: Browser types that name an allowed image. These are advisory, not a gate.
IMAGE_CONTENT_TYPES = frozenset({"image/jpeg", "image/jpg", "image/png", "image/webp"})

#: Decoded image formats RHP stores. MPO is a multi-picture JPEG container
#: produced by some iPhones; its primary image is an ordinary JPEG.
IMAGE_FORMATS = frozenset({"JPEG", "MPO", "PNG", "WEBP"})
CANONICAL_IMAGE_SUFFIX = {"JPEG": ".jpg", "MPO": ".jpg", "PNG": ".png", "WEBP": ".webp"}
IMAGE_SUFFIXES = {
    "JPEG": {".jpg", ".jpeg"},
    "MPO": {".jpg", ".jpeg"},
    "PNG": {".png"},
    "WEBP": {".webp"},
}
HEIC_MIME_TYPES = frozenset({"image/heic", "image/heif"})
HEIC_SUFFIXES = frozenset({".heic", ".heif"})

#: A stored image is never larger than this on either side.
IMAGE_MAX_DIMENSION = 6000


def validate_image_upload(image, *, max_bytes: int, max_dimension: int = IMAGE_MAX_DIMENSION):
    """Validate an uploaded image, returning it ready for the storage backend.

    A value without ``content_type`` is a file already stored rather than a fresh
    upload; Django has validated that one, and opening it here would leave a file
    handle open for the test suite to trip over.
    """
    if not image or not hasattr(image, "content_type"):
        return image

    if image.size > max_bytes:
        raise ValidationError(
            f"That image is larger than {max_bytes // (1024 * 1024)} MB. Resize it and try again."
        )

    content_type = getattr(image, "content_type", "").lower()
    suffix = Path(image.name or "").suffix.lower()
    try:
        with Image.open(image) as opened:
            width, height = opened.size
            image_format = opened.format
    except (UnidentifiedImageError, OSError, ValueError) as error:
        if content_type in HEIC_MIME_TYPES or suffix in HEIC_SUFFIXES:
            raise ValidationError(
                "HEIC/HEIF photos are not supported. Export the photo as JPEG and try again."
            ) from error
        raise ValidationError("That file is not an image RHP can read.") from error
    finally:
        # Pillow leaves the pointer inside the file; the storage backend needs to
        # read it from the start.
        image.seek(0)

    if image_format not in IMAGE_FORMATS:
        raise ValidationError(
            "Upload a JPEG, PNG, or WebP image. HEIC/HEIF photos must be exported as JPEG first."
        )
    if width > max_dimension or height > max_dimension:
        raise ValidationError(f"That image is larger than {max_dimension}×{max_dimension} pixels.")

    if suffix not in IMAGE_SUFFIXES[image_format]:
        stem = Path(image.name or "").stem or "image"
        image.name = f"{stem}{CANONICAL_IMAGE_SUFFIX[image_format]}"
    return image
