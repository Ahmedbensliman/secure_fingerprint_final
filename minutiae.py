from __future__ import annotations

import csv
from dataclasses import dataclass
from math import atan2, degrees
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial import KDTree


@dataclass
class Minutia:
    """Single fingerprint minutia point with position, orientation, and type."""

    x: int
    y: int
    angle: float
    kind: str  # "ending" | "bifurcation"


_CW_OFFSETS = [(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]


def crossing_number(skeleton: np.ndarray, x: int, y: int) -> int:
    """Count 0→1 transitions in the 8-neighborhood; CN = transitions // 2."""
    p = [1 if skeleton[y + dy, x + dx] > 0 else 0 for dy, dx in _CW_OFFSETS]
    transitions = sum(abs(p[i] - p[(i + 1) % 8]) for i in range(8))
    return transitions // 2


def compute_angle(skeleton: np.ndarray, x: int, y: int, window_size: int = 9) -> float:
    """Estimate ridge orientation at (x, y) using Sobel gradients in a local window."""
    h, w = skeleton.shape
    half = window_size // 2
    x0, x1 = max(0, x - half), min(w, x + half + 1)
    y0, y1 = max(0, y - half), min(h, y + half + 1)

    patch = skeleton[y0:y1, x0:x1].astype(np.float32)
    gx = cv2.Sobel(patch, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(patch, cv2.CV_32F, 0, 1, ksize=3)

    Gx, Gy = np.sum(gx), np.sum(gy)
    angle_deg = (degrees(atan2(Gy, Gx)) + 90.0) if (Gx != 0 or Gy != 0) else 0.0
    return angle_deg % 180.0


def extract_minutiae(skeleton: np.ndarray) -> list[Minutia]:
    """Detect all ridge endings (CN=1) and bifurcations (CN=3) in the skeleton."""
    h, w = skeleton.shape
    minutiae: list[Minutia] = []

    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if skeleton[y, x] == 0:
                continue
            cn = crossing_number(skeleton, x, y)
            if cn == 1:
                kind = "ending"
            elif cn == 3:
                kind = "bifurcation"
            else:
                continue
            minutiae.append(
                Minutia(x=x, y=y, angle=compute_angle(skeleton, x, y), kind=kind)
            )

    return minutiae


def filter_minutiae_by_distance(
    minutiae: list[Minutia], min_distance: float = 10.0
) -> list[Minutia]:
    """Remove duplicate minutiae closer than min_distance pixels using a KDTree."""
    if not minutiae:
        return []

    coords = np.array([[m.x, m.y] for m in minutiae], dtype=np.float32)
    tree = KDTree(coords)
    kept = np.ones(len(minutiae), dtype=bool)

    for i in range(len(minutiae)):
        if not kept[i]:
            continue  # ← fix: skip already-suppressed points
        neighbours = tree.query_ball_point(
            [minutiae[i].x, minutiae[i].y], min_distance, p=2
        )
        for j in neighbours:
            if j != i:
                kept[j] = False

    return [m for i, m in enumerate(minutiae) if kept[i]]


_RED = (0, 0, 255)
_BLUE = (255, 0, 0)
_GREEN = (0, 255, 0)

_CIRCLE_RADIUS = 5
_ARROW_LENGTH = 12


def draw_minutiae(image: np.ndarray, minutiae: list[Minutia]) -> np.ndarray:
    """Overlay red/blue circles and green orientation lines on the image."""
    out = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR) if image.ndim == 2 else image.copy()

    for m in minutiae:
        color = _RED if m.kind == "ending" else _BLUE
        cv2.circle(out, (m.x, m.y), _CIRCLE_RADIUS, color, -1)
        rad = np.radians(m.angle)
        ex, ey = (
            int(m.x + _ARROW_LENGTH * np.cos(rad)),
            int(m.y + _ARROW_LENGTH * np.sin(rad)),
        )
        ex_, ey_ = (
            int(m.x - _ARROW_LENGTH * np.cos(rad)),
            int(m.y - _ARROW_LENGTH * np.sin(rad)),
        )
        cv2.line(out, (ex_, ey_), (ex, ey), _GREEN, 1)

    return out


def get_minutiae_statistics(
    minutiae: list[Minutia], image_shape: tuple[int, int] | None = None
) -> dict:
    """Return count, type breakdown, angle stats, and optional spatial density."""
    if not minutiae:
        return {
            "total": 0,
            "endings": 0,
            "bifurcations": 0,
            "avg_angle": 0.0,
            "std_angle": 0.0,
            "avg_angle_endings": 0.0,
            "avg_angle_bifurcations": 0.0,
            "density_per_100px": 0.0,
        }

    endings = [m for m in minutiae if m.kind == "ending"]
    bifurcations = [m for m in minutiae if m.kind == "bifurcation"]
    all_angles = [m.angle for m in minutiae]

    density = 0.0
    if image_shape:
        h, w = image_shape
        area = (h * w) / (100 * 100)
        density = round(len(minutiae) / area, 4) if area > 0 else 0.0

    return {
        "total": len(minutiae),
        "endings": len(endings),
        "bifurcations": len(bifurcations),
        "avg_angle": float(np.mean(all_angles)),
        "std_angle": float(np.std(all_angles)),
        "avg_angle_endings": float(np.mean([m.angle for m in endings]))
        if endings
        else 0.0,
        "avg_angle_bifurcations": float(np.mean([m.angle for m in bifurcations]))
        if bifurcations
        else 0.0,
        "density_per_100px": density,
    }


def save_minutiae_csv(minutiae: list[Minutia], path: Path | str) -> None:
    """Persist minutiae list to CSV with columns: x, y, angle_deg, type."""
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["x", "y", "angle_deg", "type"])
        for m in minutiae:
            writer.writerow([m.x, m.y, f"{m.angle:.2f}", m.kind])
