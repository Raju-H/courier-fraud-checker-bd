import re

from .exceptions import ValidationError

_BD_PHONE_REGEX = re.compile(r"^01[3-9][0-9]{8}$")


def validate_phone_number(phone: str) -> None:
    """Validate a Bangladeshi phone number.

    The number must be 11 digits starting with 01[3-9], without the +88 prefix.
    Example valid number: 01712345678

    Raises:
        ValidationError: If the phone number format is invalid.
    """
    if not phone or not _BD_PHONE_REGEX.match(phone):
        raise ValidationError(
            "Invalid Bangladeshi phone number. "
            "Do not include the +88 prefix. "
            "Use the local format (e.g., 01712345678)."
        )
