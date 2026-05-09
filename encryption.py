"""
Fingerprint Template Encryption Module

Role: Ensure confidentiality of stored biometric templates
Technology: Fernet (symmetric encryption — AES-128-CBC + HMAC-SHA256)
"""

import json
import os
from pathlib import Path
from typing import Protocol, runtime_checkable

from cryptography.fernet import Fernet, InvalidToken


@runtime_checkable
class FingerprintTemplateProtocol(Protocol):
    """Duck-type contract for FingerprintTemplate (avoids circular import)."""

    vector: list
    histogram: list
    n_minutiae: int
    kind_ratio: float
    version: str


_DEFAULT_KEY_FILE = os.environ.get(
    "FINGERPRINT_KEY_FILE",
    "secure_fingerprint/.keys/master.key",
)


class TemplateEncryption:
    """Encrypt/decrypt fingerprint templates using Fernet (AES-128-CBC + HMAC-SHA256)."""

    def __init__(self, key_file: str | None = None) -> None:
        """Load or generate a Fernet key from key_file (or env var fallback)."""
        self.key_file = Path(key_file or _DEFAULT_KEY_FILE)
        self.cipher: Fernet | None = None
        self.key_file.parent.mkdir(parents=True, exist_ok=True)
        self._load_or_generate_key()

    def _load_or_generate_key(self) -> None:
        """Load existing Fernet key from disk, or generate and persist a new one."""
        if self.key_file.exists():
            key = self.key_file.read_bytes()
        else:
            key = Fernet.generate_key()
            self.key_file.write_bytes(key)
            self._secure_key_file()
        self.cipher = Fernet(key)

    def _secure_key_file(self) -> None:
        """Restrict key file to owner-only read/write (Unix only)."""
        try:
            os.chmod(self.key_file, 0o600)
        except NotImplementedError:
            pass
        except OSError as exc:
            raise RuntimeError(
                f"Failed to set permissions on key file {self.key_file}: {exc}"
            ) from exc

    def encrypt_template(self, template_data: str) -> str:
        """Encrypt a JSON string and return a Base64-encoded ciphertext string."""
        if self.cipher is None:
            raise RuntimeError("Cipher not initialised — key load failed.")
        return self.cipher.encrypt(template_data.encode("utf-8")).decode("utf-8")

    def decrypt_template(self, encrypted_data: str) -> str:
        """Decrypt a Base64-encoded ciphertext string back to plaintext JSON."""
        if self.cipher is None:
            raise RuntimeError("Cipher not initialised — key load failed.")
        try:
            return self.cipher.decrypt(encrypted_data.encode("utf-8")).decode("utf-8")
        except InvalidToken as exc:
            raise ValueError("Decryption failed: invalid token or wrong key.") from exc

    def save_encrypted_template(self, template_data: str, output_file: str) -> None:
        """Encrypt template_data and write ciphertext to output_file."""
        encrypted = self.encrypt_template(template_data)
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(encrypted, encoding="utf-8")

    def load_encrypted_template(self, input_file: str) -> str:
        """Read and decrypt an encrypted template file, returning plaintext JSON."""
        input_path = Path(input_file)
        if not input_path.exists():
            raise FileNotFoundError(f"Encrypted template not found: {input_file}")
        return self.decrypt_template(input_path.read_text(encoding="utf-8"))

    def encrypt_dict_template(self, template_dict: dict) -> str:
        """Serialize dict to JSON and encrypt."""
        return self.encrypt_template(json.dumps(template_dict))

    def decrypt_dict_template(self, encrypted_data: str) -> dict:
        """Decrypt and deserialize JSON back to dict."""
        return json.loads(self.decrypt_template(encrypted_data))


def encrypt_fingerprint_template(
    template: FingerprintTemplateProtocol,
    user_id: str,
    output_file: str | None = None,
    enc: TemplateEncryption | None = None,
) -> str:
    """Serialize and encrypt a FingerprintTemplate; optionally write to output_file."""
    if enc is None:
        enc = TemplateEncryption()

    template_dict = {
        "user_id": user_id,
        "vector": template.vector,
        "histogram": template.histogram,  # ← fix: was missing, breaks matching
        "n_minutiae": template.n_minutiae,
        "kind_ratio": template.kind_ratio,
        "version": template.version,
    }

    encrypted = enc.encrypt_template(json.dumps(template_dict))

    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(encrypted, encoding="utf-8")

    return encrypted


def decrypt_fingerprint_template(
    encrypted_data: str,
    enc: TemplateEncryption | None = None,
) -> dict:
    """Decrypt an encrypted template, returning dict with all fields including histogram."""
    if enc is None:
        enc = TemplateEncryption()
    return enc.decrypt_dict_template(encrypted_data)


if __name__ == "__main__":
    print("=" * 60)
    print("ENCRYPTION MODULE — SELF-TEST")
    print("=" * 60)

    sample = {
        "user_id": "user_001",
        "vector": ["abc123def456"] * 128,
        "histogram": [0] * 128,
        "n_minutiae": 30,
        "kind_ratio": 0.62,
        "version": "1.0",
    }

    enc = TemplateEncryption()
    sample_json = json.dumps(sample)

    print("\n✅ Test 1: Encrypt / Decrypt (string)")
    ciphertext = enc.encrypt_template(sample_json)
    assert enc.decrypt_template(ciphertext) == sample_json
    print("   Round-trip: OK")

    print("\n✅ Test 2: File Storage")
    enc.save_encrypted_template(sample_json, "secure_fingerprint/outputs/test.enc")
    assert (
        enc.load_encrypted_template("secure_fingerprint/outputs/test.enc")
        == sample_json
    )
    print("   File round-trip: OK")

    print("\n✅ Test 3: Dict Helpers")
    assert enc.decrypt_dict_template(enc.encrypt_dict_template(sample)) == sample
    print("   Dict round-trip: OK")

    print("\n✅ Test 4: InvalidToken Detection")
    try:
        enc.decrypt_template("notvalidbase64token==")
        print("   ERROR: should have raised ValueError")
    except ValueError:
        print("   Invalid token caught: OK")

    print("\n✓ All tests passed!")
