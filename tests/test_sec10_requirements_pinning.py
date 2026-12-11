"""SEC-10: requirements.txt must use pinned (exact) versions."""
from pathlib import Path

REQ = Path(__file__).resolve().parent.parent / "requirements.txt"


def _content() -> str:
    return REQ.read_text(encoding="utf-8")


def test_no_wildcard_versions() -> None:
    """No `>=` or `<=` ranges should remain."""
    content = _content()
    assert ">=" not in content, "SEC-10: requirements.txt still uses '>=' ranges"
    assert "<=" not in content, "SEC-10: requirements.txt still uses '<=' ranges"


def test_exact_pins_present() -> None:
    """Expected exact version pins should be present."""
    content = _content()
    for pkg in ["aiogram", "aiosqlite", "python-dotenv", "python-docx", "openpyxl"]:
        assert f"{pkg}==" in content, f"SEC-10: {pkg} not pinned"


if __name__ == "__main__":
    test_no_wildcard_versions()
    test_exact_pins_present()
    print("SEC-10 tests passed.")