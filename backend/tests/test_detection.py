"""Hardware-independent unit and integration tests for Part 8 OpenCV object detection."""

import cv2
import numpy as np
import pytest

from app.vision import encode_image
from app.vision.detection import (
    DetectionConfig,
    DetectionEngine,
    HSVRange,
    InvalidDetectionConfigError,
    InvalidImageInputError,
    annotate_frame,
    apply_gaussian_blur,
    apply_median_blur,
    bgr_to_hsv,
    compute_centroid,
)


def _make_multi_object_scene() -> np.ndarray:
    """Create a deterministic 400x300 BGR scene with 4 known coloured shapes on dark background."""
    img = np.zeros((300, 400, 3), dtype=np.uint8)
    # Red square centered at (65, 65), 50x50
    cv2.rectangle(img, (40, 40), (90, 90), (0, 0, 230), -1)
    # Green circle centered at (200, 80), radius 30
    cv2.circle(img, (200, 80), 30, (0, 220, 0), -1)
    # Blue rectangle centered at (320, 90), 80x40
    cv2.rectangle(img, (280, 70), (360, 110), (230, 0, 0), -1)
    # Yellow triangle centered around (150, 220)
    tri = np.array([[150, 180], [110, 250], [190, 250]], dtype=np.int32)
    cv2.fillPoly(img, [tri], (0, 230, 230))
    return img


def test_preprocessing_and_invalid_inputs() -> None:
    img = _make_multi_object_scene()
    orig = img.copy()

    hsv = bgr_to_hsv(img)
    assert hsv.shape == img.shape
    assert np.array_equal(img, orig)

    g = apply_gaussian_blur(img, 5)
    m = apply_median_blur(img, 5)
    assert g.shape == img.shape and m.shape == img.shape
    assert np.array_equal(img, orig)

    with pytest.raises(InvalidImageInputError):
        bgr_to_hsv(np.array([], dtype=np.uint8))


def test_multi_colour_shape_bbox_and_centroid_accuracy() -> None:
    img = _make_multi_object_scene()
    engine = DetectionEngine(DetectionConfig(method="colour", min_area_pixels=200.0))
    result = engine.detect(img, source_is_simulated=True)

    assert len(result.objects) == 4
    by_label = {obj.label: obj for obj in result.objects}
    assert set(by_label.keys()) == {"red", "green", "blue", "yellow"}

    # Red square at (65, 65)
    red = by_label["red"]
    assert red.shape == "square"
    assert abs(red.center_pixel.x - 65.0) <= 2.5
    assert abs(red.center_pixel.y - 65.0) <= 2.5
    assert red.score is None

    # Green circle at (200, 80)
    green = by_label["green"]
    assert green.shape == "circle"
    assert abs(green.center_pixel.x - 200.0) <= 2.5
    assert abs(green.center_pixel.y - 80.0) <= 2.5

    # Blue rectangle at (320, 90)
    blue = by_label["blue"]
    assert blue.shape == "rectangle"
    assert abs(blue.center_pixel.x - 320.0) <= 2.5
    assert abs(blue.center_pixel.y - 90.0) <= 2.5

    # Yellow triangle
    yellow = by_label["yellow"]
    assert yellow.shape == "triangle"

    # Unique deterministic object IDs
    ids = [obj.object_id for obj in result.objects]
    assert ids == ["object_001", "object_002", "object_003", "object_004"]


def test_no_object_image_custom_hsv_and_degenerate_contour() -> None:
    blank = np.zeros((200, 200, 3), dtype=np.uint8)
    engine = DetectionEngine()
    empty_res = engine.detect(blank)
    assert len(empty_res.objects) == 0

    # Custom magenta HSV range
    magenta_img = np.zeros((200, 200, 3), dtype=np.uint8)
    cv2.rectangle(magenta_img, (60, 60), (140, 140), (220, 0, 220), -1)
    custom_cfg = DetectionConfig(
        enabled_colours=("magenta",),
        custom_colour_ranges={"magenta": (HSVRange((140, 80, 60), (165, 255, 255)),)},
    )
    res_m = DetectionEngine(custom_cfg).detect(magenta_img)
    assert len(res_m.objects) == 1
    assert res_m.objects[0].label == "magenta"

    # Degenerate contour
    assert compute_centroid(np.array([[[0, 0]], [[1, 1]]], dtype=np.int32)) is None

    # Invalid config
    with pytest.raises(InvalidDetectionConfigError):
        DetectionConfig(blur_kernel=4).validate()


def test_annotation_preserves_original_and_encodes() -> None:
    img = _make_multi_object_scene()
    orig = img.copy()
    engine = DetectionEngine()
    result, annotated = engine.process_frame(img)

    assert np.array_equal(img, orig)
    assert not np.array_equal(annotated, orig)
    encoded = encode_image(annotated, "jpg")
    assert len(encoded) > 100
    assert len(result.objects) == 4
