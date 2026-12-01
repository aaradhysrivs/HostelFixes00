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
    import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from auth import _hash_password, _verify_password, signup_user, login_user
from validator import sanitize_text

def test_pbkdf2_password_hashing():
    hashed = _hash_password("SecurePass@2026")
    assert ":" in hashed
    assert _verify_password("SecurePass@2026", hashed) is True
    assert _verify_password("WrongPass@2026", hashed) is False


def test_input_sanitization():
    dirty = "<script>alert('xss')</script> Water pipe leaking in Block B"
    cleaned = sanitize_text(dirty)
    assert "<script>" not in cleaned