"""VISION-X top-level system integration package (Part 15)."""

from app.system.system_manager import (
    SystemManager,
    VISION_X_VERSION,
    shared_system_manager,
)

__all__ = ["SystemManager", "VISION_X_VERSION", "shared_system_manager"]
