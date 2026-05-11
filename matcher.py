"""
Fingerprint Matcher

Role: Compare a probe template against all enrolled templates in the DB
      and return a match decision with a confidence score.
"""

from __future__ import annotations

from dataclasses import dataclass

from encryption import (
    TemplateEncryption,
    decrypt_fingerprint_template,
    encrypt_fingerprint_template,
)
from storage_manager import StorageManager
from template_generator import FingerprintTemplate, compare_templates

MATCH_THRESHOLD = 0.72


@dataclass
class MatchResult:
    """Result of a single probe-vs-enrolled comparison."""

    user_id: str
    score: float
    matched: bool


@dataclass
class AuthResult:
    """Final authentication decision returned to the caller."""

    granted: bool
    user_id: str | None
    score: float
    message: str


class FingerprintMatcher:
    """
    Match a probe FingerprintTemplate against the enrolled database.

    Typical flow
    ────────────
    1. Enroll   → matcher.enroll(user_id, template)
    2. Identify → result = matcher.identify(probe_template)
    """

    def __init__(
        self,
        storage: StorageManager = None,
        enc: TemplateEncryption = None,
        threshold: float = MATCH_THRESHOLD,
    ) -> None:
        """Initialize matcher with shared storage and encryption instances."""
        self.storage = storage or StorageManager()
        self.enc = enc or TemplateEncryption()
        self.threshold = threshold

    # ── ENROLLMENT ────────────────────────────────────────────────────────────

    def enroll(self, user_id: str, template: FingerprintTemplate) -> int:
        """Encrypt and store a template; raises ValueError if user already enrolled."""
        encrypted = encrypt_fingerprint_template(template, user_id, enc=self.enc)
        return self.storage.save_template(
            user_id=user_id,
            encrypted_template=encrypted,
            n_minutiae=template.n_minutiae,
            kind_ratio=template.kind_ratio,
        )

    def update_enrollment(self, user_id: str, template: FingerprintTemplate) -> bool:
        """Re-enroll an existing user with a new template."""
        encrypted = encrypt_fingerprint_template(template, user_id, enc=self.enc)
        return self.storage.update_template(
            user_id=user_id,
            encrypted_template=encrypted,
            n_minutiae=template.n_minutiae,
            kind_ratio=template.kind_ratio,
        )

    # ── IDENTIFICATION ────────────────────────────────────────────────────────

    def identify(self, probe: FingerprintTemplate) -> AuthResult:
        """1-to-N search: compare probe against every enrolled template."""
        all_rows = self.storage.get_all_templates()

        if not all_rows:
            return AuthResult(
                granted=False,
                user_id=None,
                score=0.0,
                message="No enrolled users in database.",
            )

        best: MatchResult | None = None

        for row in all_rows:
            try:
                template_dict = decrypt_fingerprint_template(
                    row["encrypted_template"], enc=self.enc
                )
                enrolled = FingerprintTemplate(
                    vector=template_dict["vector"],
                    histogram=template_dict["histogram"],
                    n_minutiae=template_dict["n_minutiae"],
                    kind_ratio=template_dict["kind_ratio"],
                    version=template_dict.get("version", "1.0"),
                )
                score = compare_templates(probe, enrolled)
                result = MatchResult(
                    user_id=row["user_id"],
                    score=round(score, 4),
                    matched=score >= self.threshold,
                )
                if best is None or result.score > best.score:
                    best = result
            except Exception:
                continue

        if best and best.matched:
            return AuthResult(
                granted=True,
                user_id=best.user_id,
                score=best.score,
                message=f"Access granted — matched user '{best.user_id}'.",
            )

        return AuthResult(
            granted=False,
            user_id=None,
            score=best.score if best else 0.0,
            message="Access denied — no match found.",
        )

    def verify(self, user_id: str, probe: FingerprintTemplate) -> AuthResult:
        """1-to-1 verification: compare probe against one specific enrolled user."""
        row = self.storage.get_template(user_id)
        if row is None:
            return AuthResult(
                granted=False,
                user_id=user_id,
                score=0.0,
                message=f"User '{user_id}' not enrolled.",
            )

        try:
            template_dict = decrypt_fingerprint_template(
                row["encrypted_template"], enc=self.enc
            )
            enrolled = FingerprintTemplate(
                vector=template_dict["vector"],
                histogram=template_dict["histogram"],
                n_minutiae=template_dict["n_minutiae"],
                kind_ratio=template_dict["kind_ratio"],
                version=template_dict.get("version", "1.0"),
            )
        except Exception as exc:
            return AuthResult(
                granted=False,
                user_id=user_id,
                score=0.0,
                message=f"Failed to load enrolled template: {exc}",
            )

        score = compare_templates(probe, enrolled)
        granted = score >= self.threshold

        # Additional safety: ensure the probe does not best-match a different enrolled user.
        # This prevents a fingerprint already enrolled for user A being used to sign in as user B.
        numeric_user_id = row.get("user_id")
        best_other = self.identify(probe)
        if best_other.granted and best_other.user_id is not None and int(best_other.user_id) != int(numeric_user_id):
            return AuthResult(
                granted=False,
                user_id=user_id,
                score=round(score, 4),
                message=(
                    f"Access denied — probe best matches user '{best_other.user_id}' (score {best_other.score})."
                ),
            )

        return AuthResult(
            granted=granted,
            user_id=user_id,
            score=round(score, 4),
            message=(
                f"Access granted — verified '{user_id}'."
                if granted
                else f"Access denied — score {score:.4f} below threshold {self.threshold}."
            ),
        )

    def is_enrolled(self, user_id: str) -> bool:
        """Return True if user_id has an enrolled template in the database."""
        return self.storage.template_exists(user_id)
