"""Top-level v1 API router."""

from fastapi import APIRouter

from app.api.v1.actuators import router as actuators_router
from app.api.v1.actuators_calibration import router as actuators_cal_router
from app.api.v1.calibration import router as calibration_router
from app.api.v1.communication import router as communication_router
from app.api.v1.detection import router as detection_router
from app.api.v1.health import router as health_router
from app.api.v1.kinematics import router as kinematics_router
from app.api.v1.motion import router as motion_router
from app.api.v1.pick_place import router as pick_place_router
from app.api.v1.robot import router as robot_router
from app.api.v1.simulation import router as simulation_router
from app.api.v1.system import router as system_router
from app.api.v1.vision import router as vision_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(robot_router)
api_router.include_router(kinematics_router)
api_router.include_router(motion_router)
api_router.include_router(simulation_router)
api_router.include_router(vision_router)
api_router.include_router(detection_router)
api_router.include_router(calibration_router)
api_router.include_router(communication_router)
api_router.include_router(actuators_router)
api_router.include_router(actuators_cal_router)
api_router.include_router(pick_place_router)
api_router.include_router(system_router)
