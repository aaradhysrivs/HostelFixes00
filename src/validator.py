"""Security and input validation utilities for Hostel Grievance AI."""

import hashlib
import re

MAX_TEXT_LENGTH = 500
CSV_INJECTION_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_text(text: str) -> str:
    """Clean user input to prevent XSS, CSV formula injection, and oversized payloads."""
    if not isinstance(text, str):
        raise ValueError("Input must be a string.")

    # Remove HTML/script tags
    cleaned = re.sub(r"<[^>]*?>", "", text)
    cleaned = cleaned.strip()

    # Prevent CSV formula injection
    while cleaned.startswith(CSV_INJECTION_PREFIXES):
        cleaned = cleaned[1:].lstrip()

    if not cleaned:
        raise ValueError("Complaint text cannot be empty.")

    return cleaned[:MAX_TEXT_LENGTH]


def anonymize_student_id(student_id: str) -> str:
    """Hash student ID using SHA-256 so raw PII is never stored."""
    cleaned = student_id.strip().lower().encode("utf-8")
    return hashlib.sha256(cleaned).hexdigest()[:12]