# VISION-X Object Detection Architecture (Part 8)

## 1. Overview

The VISION-X object detection subsystem (`backend/app/vision/detection/`) builds directly on Part 7's OpenCV camera/image pipeline to perform configurable HSV colour segmentation, external contour extraction, approximate geometric shape classification, bounding-box/centroid computation, and non-destructive image annotation.

## 2. Detection Methods & Classes

- **Methods**: `colour` (HSV segmentation + contour analysis) and `contour` (Otsu grayscale thresholding + contour analysis).
- **Default Colours**: `red` (dual-range HSV hue wraparound `[0..10]` and `[170..179]`), `green`, `blue`, `yellow`, plus arbitrary `custom_colour_ranges`.
- **Approximate Geometric Shapes**: `circle`, `square`, `rectangle`, `triangle`, `polygon`, `unknown`.
- **Non-Probabilistic Scoring**: Geometric detectors return `score: null` rather than fabricated confidence percentages.

## 3. Coordinate Convention

- Top-left pixel origin `(0, 0)`, `X` right, `Y` downward (`coordinate_convention: "top_left_pixel_xy"`).
- Pixel coordinates are **not** physical robot XYZ coordinates (pixel-to-world calibration belongs to Part 9).

## 4. FastAPI Endpoints

- `GET /api/v1/vision/detection/info`
- `GET /api/v1/vision/detection/status`
- `POST /api/v1/vision/detection/configure`
- `POST /api/v1/vision/detection/run`
- `GET /api/v1/vision/detection/latest`
- `GET /api/v1/vision/detection/annotated`
