"use client";

import { useCallback, useEffect, useState } from "react";
import { API_BASE_URL, ApiError, apiGet, apiPost } from "../lib/api/client";

type SectionId =
  | "overview"
  | "camera"
  | "detection"
  | "calibration"
  | "robot"
  | "mechanical"
  | "kinematics"
  | "motion"
  | "simulation"
  | "pick_place"
  | "actuators"
  | "communication"
  | "diagnostics"
  | "settings";

const NAV_ITEMS: { id: SectionId; label: string }[] = [
  { id: "overview", label: "1. Overview" },
  { id: "camera", label: "2. Camera & Vision" },
  { id: "detection", label: "3. Object Detection" },
  { id: "calibration", label: "4. Calibration" },
  { id: "robot", label: "5. Robot Model" },
  { id: "mechanical", label: "5a. Mechanical Collision Baseline" },
  { id: "kinematics", label: "6. Kinematics" },
  { id: "motion", label: "7. Motion Planning" },
  { id: "simulation", label: "8. Simulation" },
  { id: "pick_place", label: "9. Pick & Place" },
  { id: "actuators", label: "10. Actuators (M1–M4)" },
  { id: "communication", label: "11. Communication" },
  { id: "diagnostics", label: "12. Diagnostics" },
  { id: "settings", label: "13. Settings" },
];

const SECTION_ENDPOINTS: Record<SectionId, string> = {
  overview: "/health",
  camera: "/vision/camera/status",
  detection: "/vision/detection/status",
  calibration: "/vision/calibration/status",
  robot: "/robot/info",
  mechanical: "/robot/collision-baseline",
  kinematics: "/kinematics/info",
  motion: "/motion/info",
  simulation: "/simulation/status",
  pick_place: "/pick-place/status",
  actuators: "/actuators/info",
  communication: "/communication/status",
  diagnostics: "/actuators/safety/diagnostics",
  settings: "/actuators/calibration/status",
};

interface HeaderSummary {
  backendOnline: boolean;
  simulationState: string;
  commState: string;
  hardwareConnected: boolean;
  estopLatched: boolean;
  lastUpdated: string | null;
}

export default function DashboardShell() {
  const [active, setActive] = useState<SectionId>("overview");
  const [header, setHeader] = useState<HeaderSummary>({
    backendOnline: false,
    simulationState: "unknown",
    commState: "disconnected",
    hardwareConnected: false,
    estopLatched: false,
    lastUpdated: null,
  });
  const [sectionData, setSectionData] = useState<unknown>(null);
  const [actionResult, setActionResult] = useState<unknown>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const refreshHeader = useCallback(async () => {
    try {
      const [health, sim, comm, safety] = await Promise.all([
        apiGet<{ status: string }>("/health"),
        apiGet<{ initialized?: boolean; running?: boolean }>("/simulation/status").catch(() => null),
        apiGet<{ connection_state?: string; hardware_connected?: boolean; is_simulated?: boolean }>(
          "/communication/status"
        ).catch(() => null),
        apiGet<{ estop_latched?: boolean }>("/actuators/safety/status").catch(() => null),
      ]);
      setHeader({
        backendOnline: health.status === "ok",
        simulationState: sim?.initialized ? (sim.running ? "running" : "initialized") : "stopped",
        commState: comm?.is_simulated
          ? `simulated (${comm.connection_state ?? "unknown"})`
          : comm?.connection_state ?? "disconnected",
        hardwareConnected: Boolean(comm?.hardware_connected),
        estopLatched: Boolean(safety?.estop_latched),
        lastUpdated: new Date().toISOString(),
      });
    } catch {
      setHeader((prev) => ({
        ...prev,
        backendOnline: false,
        hardwareConnected: false,
        lastUpdated: new Date().toISOString(),
      }));
    }
  }, []);

  const fetchSection = useCallback(async (section: SectionId) => {
    setLoading(true);
    setError(null);
    setActionResult(null);
    try {
      const data = await apiGet<unknown>(SECTION_ENDPOINTS[section]);
      setSectionData(data);
    } catch (err) {
      setSectionData(null);
      setError(err instanceof ApiError ? err.detail : "Failed to load section data.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;

    const loadDashboard = async () => {
      try {
        const [health, sim, comm, safety] = await Promise.all([
          apiGet<{ status: string }>("/health"),
          apiGet<{ initialized?: boolean; running?: boolean }>("/simulation/status").catch(() => null),
          apiGet<{ connection_state?: string; hardware_connected?: boolean; is_simulated?: boolean }>(
            "/communication/status"
          ).catch(() => null),
          apiGet<{ estop_latched?: boolean }>("/actuators/safety/status").catch(() => null),
        ]);
        if (cancelled) return;
        setHeader({
          backendOnline: health.status === "ok",
          simulationState: sim?.initialized ? (sim.running ? "running" : "initialized") : "stopped",
          commState: comm?.is_simulated
            ? `simulated (${comm.connection_state ?? "unknown"})`
            : comm?.connection_state ?? "disconnected",
          hardwareConnected: Boolean(comm?.hardware_connected),
          estopLatched: Boolean(safety?.estop_latched),
          lastUpdated: new Date().toISOString(),
        });
      } catch {
        if (cancelled) return;
        setHeader((previous) => ({
          ...previous,
          backendOnline: false,
          hardwareConnected: false,
          lastUpdated: new Date().toISOString(),
        }));
      }

      try {
        const data = await apiGet<unknown>(SECTION_ENDPOINTS[active]);
        if (cancelled) return;
        setSectionData(data);
        setError(null);
      } catch (err) {
        if (cancelled) return;
        setSectionData(null);
        setError(err instanceof ApiError ? err.detail : "Failed to load section data.");
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    void loadDashboard();
    return () => {
      cancelled = true;
    };
  }, [active]);

  const runAction = async (path: string, body?: unknown) => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiPost<unknown>(path, body);
      setActionResult(res);
      await refreshHeader();
      await fetchSection(active);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Action failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="shell">
      <aside className="sidebar" aria-label="Dashboard navigation">
        <div className="brand">VISION-X</div>
        {NAV_ITEMS.map((item) => (
          <button
            key={item.id}
            type="button"
            className={`nav-btn${active === item.id ? " active" : ""}`}
            onClick={() => {
              setLoading(true);
              setError(null);
              setActionResult(null);
              setActive(item.id);
            }}
          >
            {item.label}
          </button>
        ))}
      </aside>

      <div className="main">
        <header className="header">
          <div className="header-badges">
            <span className="badge warn">MODE: SIMULATION ONLY</span>
            <span className={`badge ${header.backendOnline ? "ok" : "err"}`}>
              Backend: {header.backendOnline ? "Online" : "Unavailable"}
            </span>
            <span className="badge">Sim: {header.simulationState}</span>
            <span className="badge">
              Comm: {header.commState}
              {header.hardwareConnected ? " (Hardware)" : ""}
            </span>
            {header.estopLatched && <span className="badge err">E-STOP LATCHED</span>}
          </div>
          <div className="btn-row">
            <span className="muted">
              {header.lastUpdated ? `Updated ${header.lastUpdated.slice(11, 19)} UTC` : "Not synced"}
            </span>
            <button
              type="button"
              className="btn"
              onClick={() => {
                refreshHeader();
                fetchSection(active);
              }}
              disabled={loading}
            >
              Refresh
            </button>
          </div>
        </header>

        <main className="content">
          {error && <div className="error-banner" role="alert">{error}</div>}

          <section className="card">
            <h2>{NAV_ITEMS.find((n) => n.id === active)?.label}</h2>
            <p className="muted">
              Endpoint: <code>GET {SECTION_ENDPOINTS[active]}</code> · Base: <code>{API_BASE_URL}</code>
            </p>

            {active === "simulation" && (
              <div className="btn-row">
                <button type="button" className="btn primary" onClick={() => runAction("/simulation/initialize")} disabled={loading}>
                  Initialize MuJoCo
                </button>
                <button type="button" className="btn" onClick={() => runAction("/simulation/step", { steps: 20 })} disabled={loading}>
                  Step (20)
                </button>
                <button type="button" className="btn" onClick={() => runAction("/simulation/reset")} disabled={loading}>
                  Reset
                </button>
              </div>
            )}

            {active === "kinematics" && (
              <div className="btn-row">
                <button
                  type="button"
                  className="btn primary"
                  onClick={() =>
                    runAction("/kinematics/forward", {
                      joint_positions: { base_joint: 0, shoulder_joint: 0, elbow_joint: 0, gripper_joint: 0 },
                    })
                  }
                  disabled={loading}
                >
                  Run Zero-Config FK
                </button>
                <button
                  type="button"
                  className="btn"
                  onClick={() => runAction("/kinematics/inverse", { target_position: [0.18, 0.0, 0.22] })}
                  disabled={loading}
                >
                  Test IK [0.18, 0.0, 0.22]
                </button>
              </div>
            )}

            {active === "pick_place" && (
              <div className="btn-row">
                <button
                  type="button"
                  className="btn primary"
                  onClick={() =>
                    runAction("/pick-place/execute", {
                      world_objects: [
                        {
                          object_id: "sim_obj_1",
                          label: "red",
                          shape: "square",
                          robot_base_position: { x: 0.18, y: 0.0, z: 0.2 },
                        },
                      ],
                      destination_position_m: [0.16, 0.08, 0.2],
                    })
                  }
                  disabled={loading}
                >
                  Execute Simulated Pick-and-Place
                </button>
                <button type="button" className="btn" onClick={() => runAction("/pick-place/cancel")} disabled={loading}>
                  Cancel Active Task
                </button>
              </div>
            )}

            {active === "communication" && (
              <div className="btn-row">
                <button
                  type="button"
                  className="btn primary"
                  onClick={() => runAction("/communication/connect", { use_simulator: true })}
                  disabled={loading}
                >
                  Connect Simulator Transport
                </button>
                <button type="button" className="btn" onClick={() => runAction("/communication/ping")} disabled={loading}>
                  Ping
                </button>
                <button type="button" className="btn" onClick={() => runAction("/communication/disconnect")} disabled={loading}>
                  Disconnect
                </button>
              </div>
            )}

            {(active === "actuators" || active === "diagnostics") && (
              <div className="btn-row">
                <button type="button" className="btn danger" onClick={() => runAction("/actuators/safety/emergency-stop")} disabled={loading}>
                  Trigger Software E-Stop
                </button>
                <button
                  type="button"
                  className="btn"
                  onClick={() => runAction("/actuators/safety/reset", { estop_released: true })}
                  disabled={loading}
                >
                  Reset Latched Fault
                </button>
              </div>
            )}

            <div className="code-box">
              {loading
                ? "Loading live backend data..."
                : sectionData !== null
                  ? JSON.stringify(sectionData, null, 2)
                  : "No live data available (backend may be offline)."}
            </div>

            {actionResult !== null && (
              <>
                <h3>Last Action Response</h3>
                <div className="code-box">{JSON.stringify(actionResult, null, 2)}</div>
              </>
            )}
          </section>
        </main>
      </div>
    </div>
  );
}
