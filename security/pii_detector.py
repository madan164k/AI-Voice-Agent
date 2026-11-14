from __future__ import annotations

import re
import logging
from dataclasses import dataclass, field
from typing import List, Tuple

logger = logging.getLogger("security.pii")


@dataclass
class PiiPattern:
    name: str
    pattern: re.Pattern
    replacement: str
    severity: str = "MEDIUM"   


PII_PATTERNS: List[PiiPattern] = [
    PiiPattern(
        name="email",
        pattern=re.compile(
            r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b",
            re.IGNORECASE,
        ),
        replacement="[EMAIL REDACTED]",
        severity="HIGH",
    ),
    PiiPattern(
        name="phone_international",
        pattern=re.compile(
            r"\b(\+?1?\s?)?(\(?\d{3}\)?[\s.\-]?)(\d{3}[\s.\-]?\d{4})\b"
        ),
        replacement="[PHONE REDACTED]",
        severity="HIGH",
    ),
    PiiPattern(
        name="phone_pk",                        # Pakistani +92 / 03xx format
        pattern=re.compile(
            r"\b(\+92|0092|92)?[\s\-]?(3\d{2})[\s\-]?\d{7}\b"
        ),
        replacement="[PHONE REDACTED]",
        severity="HIGH",
    ),
    PiiPattern(
        name="credit_card",
        pattern=re.compile(
            r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|"
            r"3[47][0-9]{13}|6(?:011|5[0-9]{2})[0-9]{12})\b"
        ),
        replacement="[CARD NUMBER REDACTED]",
        severity="CRITICAL",
    ),
    PiiPattern(
        name="cnic_pakistan",                   # 12345-1234567-1
        pattern=re.compile(r"\b\d{5}[\-\s]\d{7}[\-\s]\d{1}\b"),
        replacement="[ID NUMBER REDACTED]",
        severity="HIGH",
    ),
    PiiPattern(
        name="api_key_secret",                  # key=abc123, secret=xyz, token=...
        pattern=re.compile(
            r"(?i)\b(?:api[_\-]?key|secret|password|passwd|pwd|token|auth|bearer)"
            r"\s*[=:]\s*['\"]?([A-Za-z0-9_\-\.]{8,})['\"]?",
            re.IGNORECASE,
        ),
        replacement="[CREDENTIAL REDACTED]",
        severity="CRITICAL",
    ),
    PiiPattern(
        name="ipv4_address",
        pattern=re.compile(
            r"\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}"
            r"(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b"
        ),
        replacement="[IP ADDRESS REDACTED]",
        severity="LOW",
    ),
]

@dataclass
class PiiScanResult:
    original_text: str
    cleaned_text: str
    pii_found: List[str] = field(default_factory=list)   # names of PII types detected
    has_pii: bool = False
    highest_severity: str = "NONE"


SEVERITY_RANK = {"NONE": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}


def scan_and_mask(text: str) -> PiiScanResult:
    """
    Scan *text* for PII, mask all occurrences, and return a PiiScanResult.

    Usage::

        result = scan_and_mask(user_query)
        if result.has_pii:
            logger.warning("PII detected in query: %s", result.pii_found)
        clean_query = result.cleaned_text
    """
    cleaned = text
    found_types: List[str] = []
    highest = "NONE"

    for pii in PII_PATTERNS:
        if pii.pattern.search(cleaned):
            cleaned = pii.pattern.sub(pii.replacement, cleaned)
            found_types.append(pii.name)
            if SEVERITY_RANK[pii.severity] > SEVERITY_RANK[highest]:
                highest = pii.severity

    has_pii = bool(found_types)
    if has_pii:
        logger.warning(
            "[PII] Detected and masked PII types=%s severity=%s in input (length=%d)",
            found_types,
            highest,
            len(text),
        )

    return PiiScanResult(
        original_text=text,
        cleaned_text=cleaned,
        pii_found=found_types,
        has_pii=has_pii,
        highest_severity=highest,
    )


def contains_credentials(text: str) -> bool:
    """Quick check: does the text look like it contains API keys or passwords?"""
    cred_pattern = PII_PATTERNS[5]   
    return bool(cred_pattern.pattern.search(text))
