"""Reusable OpenCV detection annotation utilities (never mutates original frame)."""

from __future__ import annotations

import cv2
import numpy as np

from app.vision.detection.detection_types import DetectionResult


def annotate_frame(frame: np.ndarray, result: DetectionResult) -> np.ndarray:
    """Draw bounding boxes, center points, and labels onto a copy of `frame`."""
    annotated = frame.copy()
    for obj in result.objects:
        bb = obj.bounding_box
        cx = int(round(obj.center_pixel.x))
        cy = int(round(obj.center_pixel.y))

        cv2.rectangle(
            annotated,
            (bb.x, bb.y),
            (bb.x + bb.width, bb.y + bb.height),
            (56, 189, 248),  # cyan in BGR-ish bright accent
            2,
        )
        cv2.circle(annotated, (cx, cy), 4, (0, 255, 128), -1)

        label_text = f"{obj.object_id}: {obj.label} ({obj.shape}) [{cx},{cy}]"
        text_y = max(16, bb.y - 6)
        cv2.putText(
            annotated,
            label_text,
            (bb.x, text_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )
    return annotated
