import sys
from pathlib import Path
import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))

from research.benchmarks.metrics import (
    bidirectional_surface_distance,
    bounding_box_deviation,
    ciede2000_delta_e,
    edge_preservation_sobel,
    reduction_percentage,
    silhouette_iou,
    ssim_2d,
)
from research.benchmarks.runner import summarize_series


def test_silhouette_iou_known_values():
    a = np.zeros((10, 10), dtype=np.uint8)
    b = np.zeros((10, 10), dtype=np.uint8)
    a[2:6, 2:6] = 1  # 16 px
    b[4:8, 4:8] = 1  # 16 px, overlap 2x2 = 4 px, union = 28 px
    assert silhouette_iou(a, a) == pytest.approx(1.0)
    assert silhouette_iou(a, b) == pytest.approx(4.0 / 28.0)
    assert silhouette_iou(a, 1 - a) == pytest.approx(0.0)


def test_ssim_and_edge_preservation_known_values():
    rng = np.random.default_rng(7)
    img = (rng.random((32, 32)) * 255).astype(np.uint8)
    inv = (255 - img).astype(np.uint8)
    assert ssim_2d(img, img) == pytest.approx(1.0, abs=1e-6)
    assert ssim_2d(img, inv) < 0.0
    assert edge_preservation_sobel(img, img) == pytest.approx(1.0, abs=1e-6)
    # Inverted image has identical Sobel gradient magnitude
    assert edge_preservation_sobel(img, inv) == pytest.approx(1.0, abs=1e-4)


def test_ciede2000_known_values():
    red = np.full((8, 8, 3), [255, 0, 0], dtype=np.uint8)
    blue = np.full((8, 8, 3), [0, 0, 255], dtype=np.uint8)
    assert ciede2000_delta_e(red, red) == pytest.approx(0.0, abs=1e-6)
    assert ciede2000_delta_e(red, blue) > 40.0


def test_surface_distance_and_bbox_deviation_known_values():
    # Unit cube vs shifted cube by +0.5 on X (diagonal = sqrt(3))
    pts = np.array([
        [0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0],
        [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1],
    ], dtype=np.float32)
    faces = np.array([
        [0, 1, 2], [0, 2, 3], [4, 5, 6], [4, 6, 7],
        [0, 1, 5], [0, 5, 4], [2, 3, 7], [2, 7, 6],
        [0, 3, 7], [0, 7, 4], [1, 2, 6], [1, 6, 5],
    ], dtype=np.int64)
    shifted = pts + np.array([0.5, 0.0, 0.0], dtype=np.float32)

    same = bidirectional_surface_distance(pts, faces, pts, faces, sample_count=1000, seed=42)
    assert same["bidirectional_chamfer"] < 0.03
    assert bounding_box_deviation(pts, pts) == pytest.approx(0.0)
    assert bounding_box_deviation(pts, shifted) == pytest.approx(0.5)

    diff = bidirectional_surface_distance(pts, faces, shifted, faces, sample_count=1000, seed=42)
    assert diff["bidirectional_chamfer"] > same["bidirectional_chamfer"]


def test_runner_summary_and_reduction_pct():
    s = summarize_series([10.0, 20.0, 30.0])
    assert s["mean"] == 20.0
    assert s["median"] == 20.0
    assert s["min"] == 10.0
    assert s["max"] == 30.0
    assert s["std"] == 10.0
    assert reduction_percentage(100.0, 25.0) == 75.0
