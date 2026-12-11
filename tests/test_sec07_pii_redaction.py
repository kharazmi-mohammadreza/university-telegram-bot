"""SEC-07: PIIRedactionFilter redacts sensitive patterns."""
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.utils.logger import PIIRedactionFilter, _PII_PATTERNS


def _redact(msg: str) -> str:
    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname="test",
        lineno=1,
        msg=msg,
        args=None,
        exc_info=None,
        func="test",
        sinfo=None,
    )
    f = PIIRedactionFilter()
    f.filter(record)
    return record.msg if isinstance(record.msg, str) else str(record.msg)


def test_token_redacted() -> None:
    out = _redact("token=abc123XYZsecret123 is here")
    assert "abc123XYZsecret123" not in out
    assert "token=<REDACTED>" in out


def test_file_path_redacted() -> None:
    out = _redact("path C:\\Users\\Xwo\\AppData\\secret.db found")
    assert "<FILE_PATH>" in out


def test_no_redaction_when_clean() -> None:
    out = _redact("normal message with no secrets")
    assert out == "normal message with no secrets"


if __name__ == "__main__":
    test_token_redacted()
    test_file_path_redacted()
    test_no_redaction_when_clean()
    print("SEC-07 tests passed.")