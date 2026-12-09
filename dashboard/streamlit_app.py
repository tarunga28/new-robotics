"""Optional Streamlit control/diagnostic interface for the simulation-only API."""

from __future__ import annotations

import json
import os
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import streamlit as st


DEFAULT_API = os.getenv("VISION_X_API_URL", "http://127.0.0.1:8000/api/v1").rstrip("/")
SAMPLE_TASK = {
    "world_objects": [
        {
            "object_id": "sim-object-1",
            "label": "sample",
            "shape": "unknown",
            "robot_base_position": {"x": 0.18, "y": 0.0, "z": 0.20},
        }
    ],
    "destination_position_m": [0.16, 0.08, 0.20],
}


def api_request(base_url: str, path: str, *, method: str = "GET", body: Any = None) -> Any:
    """Call the backend API and surface HTTP/transport failures as readable UI errors."""
    encoded = None if body is None else json.dumps(body).encode("utf-8")
    request = Request(
        f"{base_url.rstrip('/')}{path}",
        data=encoded,
        method=method,
        headers={"Accept": "application/json", "Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=5) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Backend returned HTTP {exc.code}: {detail}") from exc
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Backend request failed: {exc}") from exc


st.set_page_config(page_title="VISION-X Robotics", page_icon="🤖", layout="wide")
st.title("VISION-X Robotics")
st.caption("Software-first controls. Pick-and-place execution in this interface is simulation-only.")

with st.sidebar:
    st.header("Backend connection")
    api_base = st.text_input("API base URL", DEFAULT_API).strip().rstrip("/")
    st.caption("Set VISION_X_API_URL to change the default.")

overview, robot, pick_place, history = st.tabs(
    ["System overview", "Robot and diagnostics", "Pick-and-place simulation", "Task history"]
)

with overview:
    if st.button("Refresh system status", key="refresh_status"):
        st.rerun()
    try:
        status = api_request(api_base, "/system/status")
        readiness = status.get("readiness", {})
        cols = st.columns(4)
        cols[0].metric("Backend ready", "Yes" if readiness.get("backend_ready") else "No")
        cols[1].metric("Simulation", "Available" if readiness.get("simulation_available") else "Unavailable")
        cols[2].metric("ESP32", "Connected" if readiness.get("esp32_connected") else "Not connected")
        cols[3].metric("Physical hardware verified", "No" if not readiness.get("physical_hardware_verified") else "Yes")
        st.json(status)
    except RuntimeError as exc:
        st.error(str(exc))

with robot:
    if st.button("Load robot model and diagnostics", key="load_robot"):
        st.rerun()
    for title, path in (("Robot joints", "/robot/joints"), ("System diagnostics", "/system/diagnostics")):
        st.subheader(title)
        try:
            st.json(api_request(api_base, path))
        except RuntimeError as exc:
            st.error(str(exc))

with pick_place:
    st.warning("This sends a simulation request to MuJoCo. It does not command physical servos.")
    task_text = st.text_area("Simulation task JSON", value=json.dumps(SAMPLE_TASK, indent=2), height=260)
    col_plan, col_execute = st.columns(2)
    try:
        task_request = json.loads(task_text)
        if not isinstance(task_request, dict):
            raise ValueError("Task body must be a JSON object.")
    except (json.JSONDecodeError, ValueError) as exc:
        st.error(f"Invalid task JSON: {exc}")
        task_request = None
    if col_plan.button("Validate plan", disabled=task_request is None):
        try:
            st.json(api_request(api_base, "/pick-place/plan", method="POST", body=task_request))
        except RuntimeError as exc:
            st.error(str(exc))
    if col_execute.button("Execute in MuJoCo", type="primary", disabled=task_request is None):
        try:
            result = api_request(api_base, "/pick-place/execute", method="POST", body=task_request)
            st.success(f"Simulation task: {result.get('state', 'unknown')}")
            st.json(result)
        except RuntimeError as exc:
            st.error(str(exc))

with history:
    if st.button("Refresh task history", key="refresh_history"):
        st.rerun()
    try:
        result = api_request(api_base, "/pick-place/tasks")
        st.metric("Persisted recent tasks", result.get("count", 0))
        st.dataframe(result.get("tasks", []), use_container_width=True, hide_index=True)
    except RuntimeError as exc:
        st.error(str(exc))
