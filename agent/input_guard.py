"""Local defense for the free-text question.

Rejects questions that look like they carry personal data (email, phone,
national ID). Matching runs on a normalized copy; the original question is
never mutated, logged, or echoed in the error.
"""

import re
import unicodedata
from typing import Final

from agent.errors import ServiceError

_ASCII_DIGITS: Final = "0123456789"
_ARABIC_INDIC_DIGITS: Final = "٠١٢٣٤٥٦٧٨٩"
_EXTENDED_ARABIC_INDIC_DIGITS: Final = "۰۱۲۳۴۵۶۷۸۹"
_FULLWIDTH_DIGITS: Final = "\uff10\uff11\uff12\uff13\uff14\uff15\uff16\uff17\uff18\uff19"

_DIGIT_TRANSLATION: Final = str.maketrans(
    _ARABIC_INDIC_DIGITS + _EXTENDED_ARABIC_INDIC_DIGITS + _FULLWIDTH_DIGITS,
    _ASCII_DIGITS * 3,
)
# Zero-width and bidi controls would otherwise hide PII from the patterns.
_BIDI_CONTROLS: Final = dict.fromkeys(
    [*range(0x200B, 0x2010), *range(0x202A, 0x202F), *range(0x2066, 0x206A)]
)

_SEPARATOR_BETWEEN_DIGITS: Final = re.compile(r"(?<=\d)[\s().-]+(?=\d)")
_EMAIL: Final = re.compile(r"[\w.%+-]+@[\w-]+(?:\.[\w-]+)+")
_EGYPTIAN_PHONE: Final = re.compile(r"(?<!\d)(?:(?:\+?20|0020)1[0125]|01[0125])\d{8}(?!\d)")
_INTERNATIONAL_PHONE: Final = re.compile(r"\+\d{8,15}(?!\d)")
_NATIONAL_ID: Final = re.compile(r"(?<!\d)\d{14}(?!\d)")


def _normalize(question: str) -> str:
    normalized = unicodedata.normalize("NFKC", question)
    normalized = normalized.translate(_DIGIT_TRANSLATION)
    return normalized.translate(_BIDI_CONTROLS)


def _compact_digits(text: str) -> str:
    return _SEPARATOR_BETWEEN_DIGITS.sub("", text)


def check_question(question: str) -> None:
    """Raise ``ServiceError('bad_request')`` if the question carries PII."""
    normalized = _normalize(question)
    compact = _compact_digits(normalized)
    has_pii = (
        _EMAIL.search(normalized) is not None
        or _EGYPTIAN_PHONE.search(compact) is not None
        or _INTERNATIONAL_PHONE.search(compact) is not None
        or _NATIONAL_ID.search(compact) is not None
    )
    if has_pii:
        raise ServiceError("bad_request")
