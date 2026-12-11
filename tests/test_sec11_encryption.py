"""SEC-11: Field-level encryption for sensitive DB fields."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cryptography.fernet import Fernet

# A valid Fernet key is 32 url-safe base64-encoded bytes.
os.environ["DATABASE_ENCRYPTION_KEY"] = Fernet.generate_key().decode()

from app.db.database import _encrypt, _decrypt


def test_encrypt_prefix() -> None:
    enc = _encrypt("hello world")
    assert enc is not None
    assert enc.startswith("enc:v1:"), f"Expected prefix enc:v1:, got {enc[:20]}"


def test_decrypt_roundtrip() -> None:
    original = "sensitive question body here"
    enc = _encrypt(original)
    dec = _decrypt(enc)
    assert dec == original


def test_none_unchanged() -> None:
    assert _encrypt(None) is None
    assert _decrypt(None) is None


def test_plaintext_passthrough() -> None:
    # Non-prefixed values pass through unchanged (legacy rows)
    plaintext = "this is plaintext"
    assert _decrypt(plaintext) == plaintext


def test_no_key_stores_plaintext() -> None:
    """With no key configured, encryption is a no-op (graceful degradation)."""
    saved = os.environ.pop("DATABASE_ENCRYPTION_KEY", None)
    try:
        assert _encrypt("plain") == "plain"
    finally:
        if saved is not None:
            os.environ["DATABASE_ENCRYPTION_KEY"] = saved


if __name__ == "__main__":
    test_encrypt_prefix()
    test_decrypt_roundtrip()
    test_none_unchanged()
    test_plaintext_passthrough()
    test_no_key_stores_plaintext()
    print("SEC-11 tests passed.")