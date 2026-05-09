"""
Fingerprint Feature Template
Secure Print Project
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from dataclasses import asdict, dataclass
from itertools import combinations
from pathlib import Path

import numpy as np

from minutiae import Minutia

N_MINUTIAE = 30
N_BUCKETS = 128
HMAC_KEY: bytes = os.environ.get("SECURE_PRINT_KEY", "dev-key-CHANGE-ME").encode()


@dataclass
class FingerprintTemplate:
    """Stores the HMAC-protected vector and raw histogram for matching."""

    vector: list[str]  # N_BUCKETS HMAC-SHA256 hex digests  (stored in DB)
    histogram: list[int]  # raw bucket counts                  (used for matching)
    n_minutiae: int
    kind_ratio: float
    version: str = "1.0"

    def to_json(self, path: Path | str) -> None:
        """Serialize template to JSON file."""
        with open(path, "w") as f:
            json.dump(asdict(self), f, indent=2)

    @classmethod
    def from_json(cls, path: Path | str) -> FingerprintTemplate:
        """Load template from JSON file."""
        with open(path) as f:
            return cls(**json.load(f))


def _select(minutiae: list[Minutia], n: int) -> list[Minutia]:
    """Pick bifurcations first (more stable), pad with repetition if needed."""
    pool = (
        [m for m in minutiae if m.kind == "bifurcation"]
        + [m for m in minutiae if m.kind == "ending"]
    )[:n]
    if not pool:
        raise ValueError("Empty minutiae list.")
    while len(pool) < n:
        pool.append(pool[-1])
    return pool


def normalize_minutiae(minutiae: list[Minutia], n: int = N_MINUTIAE) -> np.ndarray:
    """Translate to centroid then align principal axis via PCA."""
    selected = _select(minutiae, n)
    coords = np.array([[m.x, m.y] for m in selected], dtype=np.float64)
    coords -= coords.mean(axis=0)

    cov = np.cov(coords.T)
    # Guard against degenerate case (all points identical after padding)
    if np.allclose(cov, 0):
        return coords

    eigenvalues, eigenvectors = np.linalg.eigh(cov)
    eigenvectors = eigenvectors[:, np.argsort(eigenvalues)[::-1]]
    if eigenvectors[0, 0] < 0:
        eigenvectors[:, 0] *= -1

    return (coords @ eigenvectors).astype(np.float64)


def build_distance_vector(pts: np.ndarray, n_buckets: int = N_BUCKETS) -> np.ndarray:
    """Compute all pairwise distances and quantize into a fixed-size histogram."""
    dists = np.array(
        [np.linalg.norm(pts[i] - pts[j]) for i, j in combinations(range(len(pts)), 2)]
    )
    if dists.max() == 0:
        return np.zeros(n_buckets, dtype=np.int32)

    bins = np.linspace(0, dists.max() + 1e-9, n_buckets + 1)
    histogram, _ = np.histogram(dists, bins=bins)
    return histogram.astype(np.int32)


def _hmac_bucket(idx: int, val: int, key: bytes) -> str:
    """HMAC-SHA256 of '{idx}:{val}' → 64-char hex digest."""
    return hmac.new(key, f"{idx}:{val}".encode(), hashlib.sha256).hexdigest()


def create_template(
    minutiae: list[Minutia],
    n_minutiae: int = N_MINUTIAE,
    n_buckets: int = N_BUCKETS,
    hmac_key: bytes = HMAC_KEY,
) -> FingerprintTemplate:
    """Full pipeline: Minutia list → FingerprintTemplate ready for storage and matching."""
    if len(minutiae) < 3:
        raise ValueError(f"Need at least 3 minutiae, got {len(minutiae)}.")

    pts = normalize_minutiae(minutiae, n_minutiae)
    histogram = build_distance_vector(pts, n_buckets)
    vector = [_hmac_bucket(i, int(v), hmac_key) for i, v in enumerate(histogram)]

    endings = sum(1 for m in minutiae if m.kind == "ending")
    kind_ratio = endings / len(minutiae) if minutiae else 0.0

    return FingerprintTemplate(
        vector=vector,
        histogram=histogram.tolist(),
        n_minutiae=min(len(minutiae), n_minutiae),
        kind_ratio=round(kind_ratio, 4),
    )


def compare_templates(t1: FingerprintTemplate, t2: FingerprintTemplate) -> float:
    """
    Cosine similarity on raw histograms → score in [0.0, 1.0].

    Uses histograms (not HMAC vectors) because HMAC output is non-comparable
    — even a 1-bucket shift produces a completely different digest.
    Cosine similarity tolerates small bin shifts from sensor noise.
    """
    h1 = np.array(t1.histogram, dtype=np.float64)
    h2 = np.array(t2.histogram, dtype=np.float64)

    norm1, norm2 = np.linalg.norm(h1), np.linalg.norm(h2)
    if norm1 == 0 or norm2 == 0:
        return 0.0

    return float(np.dot(h1, h2) / (norm1 * norm2))
