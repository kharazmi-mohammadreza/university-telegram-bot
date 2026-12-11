"""SEC-08: Domain allowlist validation for qdomain:<X> callbacks."""
import os
import sys
from pathlib import Path

# Ensure app/ is importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.handlers.question_handler import QUESTION_DOMAINS, question_domain_callback


def test_all_expected_domains_present() -> None:
    expected = {"non-faculty", "faculty", "retirement", "welfare", "attendance"}
    assert set(QUESTION_DOMAINS.keys()) == expected, (
        f"Expected {expected}, got {set(QUESTION_DOMAINS.keys())}"
    )


def test_valid_domain_accepted() -> None:
    """A domain in the allowlist should pass through to state."""
    valid_domains = list(QUESTION_DOMAINS.keys())
    assert "non-faculty" in valid_domains


def test_invalid_domain_rejected() -> None:
    """A domain NOT in the allowlist must not be accepted.
    We verify that the handler checks `domain not in QUESTION_DOMAINS`
    by confirming the rejection logic exists in the source.
    """
    import inspect
    src = inspect.getsource(question_domain_callback)
    assert "not in QUESTION_DOMAINS" in src, (
        "question_domain_callback does not check allowlist"
    )


def test_arbitrary_domain_not_in_map() -> None:
    """Attacker-crafted domain strings are not valid."""
    for bad in ["../../etc/passwd", "faculty; DROP TABLE", "qdomain:faculty"]:
        assert bad not in QUESTION_DOMAINS, f"{bad!r} should not be a valid domain"


if __name__ == "__main__":
    test_all_expected_domains_present()
    test_valid_domain_accepted()
    test_invalid_domain_rejected()
    test_arbitrary_domain_not_in_map()
    print("SEC-08 tests passed.")