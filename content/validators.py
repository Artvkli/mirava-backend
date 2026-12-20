from pathlib import Path
from uuid import uuid4

from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

FORMATS = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG", ".webp": "WEBP"}


def upload_path(instance, filename):
    return f"images/{uuid4().hex}{Path(filename).suffix.lower()}"


def image_file(value):
    if value.size > 5 * 1024 * 1024:
        raise ValidationError("Maximum size is 5 MiB.")
    try:
        with Image.open(value) as image:
            if (
                image.format != FORMATS.get(Path(value.name).suffix.lower())
                or image.width * image.height > 16000000
                or getattr(image, "is_animated", False)
            ):
                raise ValidationError("Use a static JPEG, PNG or WebP up to 16 megapixels.")
            image.load()
    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError,
        ValueError,
    ) as exc:
        raise ValidationError("Invalid image.") from exc
    finally:
        value.seek(0)


def strings(value):
    if not isinstance(value, list) or not all(isinstance(s, str) and s.strip() for s in value):
        raise ValidationError("Expected a list of non-empty strings.")


def objects(value, keys):
    if not isinstance(value, list) or not all(
        isinstance(item, dict)
        and all(isinstance(item.get(k), str) and item[k].strip() for k in keys)
        for item in value
    ):
        raise ValidationError(f"Expected objects with text fields {keys}.")


def blocks(value):
    objects(value, ("title", "description"))


def faq(value):
    objects(value, ("id", "question", "answer"))
    if len({item["id"] for item in value}) != len(value):
        raise ValidationError("FAQ ids must be unique.")


def sections(value):
    objects(value, ("heading",))
    for section in value:
        strings(section.get("paragraphs"))
        strings(section.get("points", []))


def references(value):
    from django.core.validators import URLValidator

    objects(value, ("title", "url"))
    for entry in value:
        URLValidator(schemes=["https"])(entry["url"])
