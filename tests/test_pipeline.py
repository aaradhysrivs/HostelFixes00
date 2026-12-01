"""Automated unit, security, regression, and performance tests."""

import os
import sys
import time
import pytest

# Allow importing from the src/ folder
sys.path.insert(0, os.path.abspath("src"))

from validator import sanitize_text, anonymize_student_id
from risk_model import predict_repeat_risk


def test_security_sanitization():
    """Ensure HTML/script tags and CSV formula prefixes are stripped."""
    dirty = "=SUM(A1)<script>alert('xss')</script> Water leak in room 302"
    clean = sanitize_text(dirty)
    assert "<script>" not in clean
    assert not clean.startswith("=")
    assert "Water leak in room 302" in clean


def test_empty_input_rejected():
    """Ensure blank complaints raise a ValueError."""
    with pytest.raises(ValueError):
        sanitize_text("   ")


def test_pii_anonymization():
    """Ensure student IDs are hashed and raw ID is never exposed."""
    hashed = anonymize_student_id("STU-2026-99")
    assert len(hashed) == 12
    assert "STU-2026-99" not in hashed


def test_repeat_risk_bounds_and_false_fix_detection():
    """Verify 'Reset MCB' quick patch on Block B Floor 3 triggers High Risk."""
    risk = predict_repeat_risk(
        block="Block B",
        floor=3,
        category="Electrical",
        resolution_mins=5,
        resolution_note="Reset MCB switch",
        hour=20,
    )
    assert 0.0 <= risk <= 1.0
    assert risk > 0.70, f"Expected high risk (>0.70), got {risk:.2f}"


def test_inference_speed():
    """Ensure single-ticket risk prediction runs in under 0.5 seconds."""
    start = time.perf_counter()
    predict_repeat_risk(
        block="Block A",
        floor=1,
        category="Wi-Fi",
        resolution_mins=10,
        resolution_note="Restarted access point router",
        hour=22,
    )
    elapsed = time.perf_counter() - start
    assert elapsed < 0.5, f"Inference too slow: {elapsed:.3f}s"