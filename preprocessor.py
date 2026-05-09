import sys
from pathlib import Path

import cv2
import numpy as np
from skimage.morphology import skeletonize

output_dir = Path("secure_fingerprint/outputs")

CLAHE_CLIP = 2.0
CLAHE_GRID = (8, 8)
GAUSSIAN_KSIZE = (5, 5)
GAUSSIAN_SIGMA = 0


def read_image(path: str) -> np.ndarray:
    """Load image from disk and convert to grayscale."""
    img = cv2.imread(path)
    if img is None:
        raise FileNotFoundError(f"Image not found at {path}")
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def apply_clahe(gray: np.ndarray) -> np.ndarray:
    """Enhance local contrast using CLAHE."""
    clahe = cv2.createCLAHE(clipLimit=CLAHE_CLIP, tileGridSize=CLAHE_GRID)
    return clahe.apply(gray)


def gaussian_blur(img: np.ndarray) -> np.ndarray:
    """Smooth image to reduce noise before thresholding."""
    return cv2.GaussianBlur(img, GAUSSIAN_KSIZE, GAUSSIAN_SIGMA)


def apply_otsu(img: np.ndarray) -> tuple[np.ndarray, float]:
    """Binarize image using Otsu's automatic threshold."""
    thresh_val, binary = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return binary, thresh_val


def apply_skeleton(binary: np.ndarray) -> np.ndarray:
    """Thin binary ridges to single-pixel width skeleton."""
    bool_img = binary > 0
    skeleton = skeletonize(bool_img)
    return (skeleton * 255).astype(np.uint8)


def run(image_path: str) -> np.ndarray:
    """Full preprocessing pipeline — returns skeleton array and saves to disk."""
    output_dir.mkdir(parents=True, exist_ok=True)
    gray = read_image(image_path)
    clahe = apply_clahe(gray)
    blurred = gaussian_blur(clahe)
    binary, _ = apply_otsu(blurred)
    skeleton = apply_skeleton(binary)
    out_path = output_dir / "skeleton.png"
    cv2.imwrite(str(out_path), skeleton)
    return skeleton


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "image.png"
    run(path)
