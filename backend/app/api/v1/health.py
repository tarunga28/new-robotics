"""Health check endpoint for the VISION-X backend API."""

from fastapi import APIRouter

from app.core.config import settings

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    summary="Backend API health check",
    description=(
        "Reports whether the VISION-X FastAPI service is running. "
        "This endpoint does not verify physical robot, ESP32, or camera connectivity."
    ),
)
def health_check() -> dict[str, str]:
    """Return service liveness without claiming physical hardware connectivity."""
    return {
        "status": "ok",
        "service": settings.app_name,
        "message": "Backend is running",
        "note": "API liveness only; physical robot, ESP32, and camera connectivity are not verified.",
    }
