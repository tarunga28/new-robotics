"""Filtering, duplicate suppression, deterministic ordering, and ID assignment."""

from __future__ import annotations

from dataclasses import replace

from app.vision.detection.bounding_box import compute_iou
from app.vision.detection.detection_config import DetectionConfig
from app.vision.detection.detection_types import DetectedObject


def filter_and_order_detections(
    objects: list[DetectedObject],
    config: DetectionConfig,
) -> tuple[DetectedObject, ...]:
    """Filter by area/size, suppress near-duplicates via IoU, sort deterministically, and assign IDs."""
    filtered = [
        obj
        for obj in objects
        if config.min_area_pixels <= obj.area_pixels <= config.max_area_pixels
        and obj.bounding_box.width >= config.min_width
        and obj.bounding_box.height >= config.min_height
    ]

    # Deterministic ordering: largest area first, then top-to-bottom, left-to-right
    filtered.sort(
        key=lambda o: (-o.area_pixels, o.bounding_box.y, o.bounding_box.x, o.label)
    )

    kept: list[DetectedObject] = []
    for candidate in filtered:
        is_duplicate = any(
            compute_iou(candidate.bounding_box, existing.bounding_box)
            >= config.iou_suppression_threshold
            for existing in kept
        )
        if not is_duplicate:
            kept.append(candidate)
        if len(kept) >= config.max_detections:
            break

    return tuple(
        replace(obj, object_id=f"object_{idx:03d}") for idx, obj in enumerate(kept, start=1)
    )
