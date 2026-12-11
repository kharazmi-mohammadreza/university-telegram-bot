"""Logging utilities with PII redaction."""
import logging
import re


# Regex patterns for sensitive data that might leak into logs.
# SEC-07: PII redaction in logging.
_PII_PATTERNS = [
    (re.compile(r"BOT_TOKEN[=:]\s*[^\s,}]+"), "BOT_TOKEN=<REDACTED>"),
    (re.compile(r"token[=:]\s*[^\s,}]+", re.IGNORECASE), "token=<REDACTED>"),
    (re.compile(r"password[=:]\s*[^\s,}]+", re.IGNORECASE), "password=<REDACTED>"),
    (re.compile(r"secret[=:]\s*[^\s,}]+", re.IGNORECASE), "secret=<REDACTED>"),
    (re.compile(r"api[_-]?key[=:]\s*[^\s,}]+", re.IGNORECASE), "api_key=<REDACTED>"),
    (re.compile(r"\b\d{8,}\b"), "<USER_ID>"),  # Telegram user IDs (8+ digits)
    (re.compile(r"[A-Za-z]:[\\/][^\s,}]+"), "<FILE_PATH>"),  # Windows absolute paths
    (re.compile(r"/[^\s,}]+/[^\s,}]+\.\w{2,4}"), "<FILE_PATH>"),  # Unix paths with extensions
]


class PIIRedactionFilter(logging.Filter):
    """Filter that redacts sensitive data from log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            msg = record.msg
            for pattern, replacement in _PII_PATTERNS:
                msg = pattern.sub(replacement, msg)
            record.msg = msg
        if record.args:
            new_args = []
            for arg in record.args:
                if isinstance(arg, str):
                    for pattern, replacement in _PII_PATTERNS:
                        arg = pattern.sub(replacement, arg)
                new_args.append(arg)
            record.args = tuple(new_args)
        return True


def get_logger(name: str = "helpdesk-bot") -> logging.Logger:
    return logging.getLogger(name)