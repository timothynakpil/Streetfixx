from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

import numpy as np
from PIL import Image, ImageOps


@dataclass
class ImageAnalysis:
    processed_image: Image.Image
    severity_score: float
    edge_intensity: float
    detail: Dict[str, float]


def _normalize(array: np.ndarray) -> np.ndarray:
    max_val = array.max()
    if max_val == 0:
        return array
    return array / max_val


def analyze_road_surface(image: Image.Image) -> ImageAnalysis:
    """Run a lightweight edge-based analysis to highlight damaged surfaces."""
    grayscale = ImageOps.grayscale(image)
    arr = np.asarray(grayscale).astype(float)
    gx, gy = np.gradient(arr)
    magnitude = np.hypot(gx, gy)

    normalized = _normalize(magnitude)
    edge_intensity = float(normalized.mean())

    severity_score = float(min(1.0, edge_intensity * 4))
    heatmap = ImageOps.colorize(
        Image.fromarray((normalized * 255).astype(np.uint8)),
        black="black",
        white="yellow",
        mid="orange",
    )

    overlay = Image.blend(grayscale.convert("RGB"), heatmap, alpha=0.5)

    detail = {
        "average_edge_intensity": edge_intensity,
        "max_gradient": float(magnitude.max()),
        "normalized_pixels_above_50pct": float((normalized > 0.5).mean()),
    }

    return ImageAnalysis(
        processed_image=overlay,
        severity_score=severity_score,
        edge_intensity=edge_intensity,
        detail=detail,
    )


def describe_severity(score: float) -> str:
    if score < 0.25:
        return "Low surface stress"
    if score < 0.5:
        return "Moderate surface stress"
    if score < 0.75:
        return "High surface stress"
    return "Critical surface stress"
