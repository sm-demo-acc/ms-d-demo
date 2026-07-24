"""Regex-based PII masking applied before any text is sent to the LLM.

Limitation: person names are NOT masked — reliable name detection needs NER
(e.g. spaCy or Microsoft Presidio), which a production version would add.
Regexes cover the structured PII in this prototype's synthetic data.
"""

from __future__ import annotations

import re

# Order matters: IBANs and order numbers contain digit groups that the
# phone regex would otherwise partially swallow.
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")

# IBAN: two letters, two check digits, 11-30 alphanumerics, optional spaces
# every four characters (CH93 0076 2011 6238 5295 7 / DE89370400440532013000).
_IBAN_RE = re.compile(r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{1,4}){3,8}\b")

# Order numbers: ORD-12345 or #123456 (5+ digits).
_ORDER_RE = re.compile(r"(?:\bORD-\d{4,}\b|#\d{5,}\b)")

# Phone numbers in Swiss/German/international formats:
# +41 79 123 45 67, 079 123 45 67, +49 170 1234567, 0041441234567.
_PHONE_RE = re.compile(
    r"(?:(?:\+|00)\d{2}|0\d{2})[\s\-/]?\d{2,4}(?:[\s\-/]?\d{2,4}){2,4}"
)


def mask_pii(text: str) -> str:
    """Return `text` with emails, IBANs, order numbers and phone numbers
    replaced by German placeholder tokens."""
    masked = _EMAIL_RE.sub("[EMAIL]", text)
    masked = _IBAN_RE.sub("[IBAN]", masked)
    masked = _ORDER_RE.sub("[BESTELLNR]", masked)
    masked = _PHONE_RE.sub("[TELEFON]", masked)
    return masked
