import re

from app.core.domain.commons.exceptions import ValidationError

_DIGITS = re.compile(r"\D")


def normalize_phone(raw: str) -> str:
    """Normalise Ethiopian mobile numbers to +2519XXXXXXXX / +2517XXXXXXXX."""
    value = raw.strip()
    digits = _DIGITS.sub("", value)
    if digits.startswith("251") and len(digits) == 12:
        local = digits[3:]
    elif digits.startswith("0") and len(digits) == 10:
        local = digits[1:]
    elif len(digits) == 9:
        local = digits
    else:
        raise ValidationError("Enter a valid Ethiopian phone number, e.g. 0911 223 344")
    if local[0] not in {"9", "7"}:
        raise ValidationError("Enter a valid Ethiopian mobile number starting with 9 or 7")
    return f"+251{local}"
