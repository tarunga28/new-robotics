"""FastAPI application entry point for the VISION-X backend."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import settings
from app.pick_place.task_store import TaskStoreError


def create_app() -> FastAPI:
    """Create and configure the VISION-X FastAPI application."""
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "VISION-X vision-guided four-actuator robotic arm API covering robot state, "
            "kinematics, motion planning, simulation, vision, serial communication, safety, "
            "calibration, pick-and-place, and system diagnostics. Physical actuator execution "
            "remains disabled by default until explicitly configured and safety-validated."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.allowed_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(api_router, prefix=settings.api_prefix)

    @application.exception_handler(TaskStoreError)
    async def task_store_error_handler(_, exc: TaskStoreError) -> JSONResponse:
        return JSONResponse(
            status_code=503,
            content={"detail": "Task history storage is unavailable.", "error": str(exc)},
        )

    @application.get("/", tags=["root"], summary="API root")
    def root() -> dict[str, str]:
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "environment": settings.app_env,
            "docs": "/docs",
            "health": f"{settings.api_prefix}/health",
        }

    return application


app = create_app()
