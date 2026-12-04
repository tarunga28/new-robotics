"""Central VISION-X communication protocol interface and shared manager."""

from app.communication.communication_config import CommunicationConfig
from app.communication.connection_manager import ConnectionManager

shared_connection_manager = ConnectionManager(CommunicationConfig())
