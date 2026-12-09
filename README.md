# VISION-X

VISION-X is a vision-guided robotic arm platform that automatically detects objects, picks them up, and places them at target positions.

## Hardware Architecture

- **Compute Host**: Raspberry Pi 5 (4GB)
- **Microcontroller**: ESP32 DevKit
- **Actuators (4 Servo Motors)**:
  - `M1`: Base
  - `M2`: Shoulder
  - `M3`: Elbow
  - `M4`: Gripper
- **Vision Sensor**: Camera for object detection

## Software Architecture

- **Backend**: Python, FastAPI, Uvicorn
- **Dashboard**: Next.js (TypeScript, App Router)
- **Computer Vision**: OpenCV (later parts)
- **Robot Modeling & Simulation**: URDF, MuJoCo (later parts)
- **Microcontroller Firmware**: ESP32 C++ (PlatformIO / Arduino framework)

## Folder Structure

```text
.
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   └── config.py
│   │   └── api/
│   │       ├── __init__.py
│   │       └── v1/
│   │           ├── __init__.py
│   │           ├── router.py
│   │           └── health.py
│   ├── tests/
│   │   ├── __init__.py
│   │   └── test_health.py
│   ├── requirements.txt
│   └── requirements-dev.txt
├── dashboard/
│   ├── src/
│   │   └── app/
│   │       ├── globals.css
│   │       ├── layout.tsx
│   │       └── page.tsx
│   ├── next.config.ts
│   ├── package.json
│   └── tsconfig.json
├── firmware/
│   └── esp32/
│       ├── src/
│       │   └── main.cpp
│       └── platformio.ini
├── robot/
│   ├── config/
│   │   └── robot.yaml
│   ├── mujoco/
│   └── urdf/
├── docs/
│   ├── architecture/
│   └── DEVELOPMENT_STATUS.md
├── scripts/
├── .env.example
├── .gitignore
└── README.md
```

## Python Installation

Ensure Python 3.11+ is installed, then create and activate a virtual environment from the repository root (or inside `backend/`):

```bash
python -m venv .venv
```

**Windows (PowerShell):**

```powershell
.venv\Scripts\activate
```

**Linux / Raspberry Pi:**

```bash
source .venv/bin/activate
```

## Backend Installation

```bash
cd backend
pip install -r requirements-dev.txt
```

## Backend Startup

From the `backend/` directory with the virtual environment activated:

```bash
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- API Root: `http://127.0.0.1:8000/`
- Health Check: `http://127.0.0.1:8000/api/v1/health` (verifies backend API only; does not verify physical robot connectivity)
- Interactive Docs: `http://127.0.0.1:8000/docs`

## Frontend Installation

Use Node.js 22 (the CI version; Next.js 16 requires Node.js 20.9 or later). From the `dashboard/` directory:

```bash
cd dashboard
npm ci
```

## Frontend Startup

Development server:

```bash
npm run dev
```

## Optional Streamlit Interface

The Next.js app remains the primary dashboard. A companion Streamlit UI is available for backend inspection and simulation-only pick-and-place workflows:

```powershell
python -m pip install -r dashboard/streamlit-requirements.txt
$env:VISION_X_API_URL = "http://127.0.0.1:8000/api/v1"
python -m streamlit run dashboard/streamlit_app.py
```

The FastAPI backend must be running first. The Streamlit interface never enables physical actuator execution.

For Raspberry Pi OS 64-bit deployment, see the [Raspberry Pi installation guide](deploy/RASPBERRY_PI.md).

## Task History Database

Task history uses the local SQLite database at `DATABASE_PATH` by default. To use PostgreSQL, set `DATABASE_URL` to a PostgreSQL connection URL before starting the backend; the URL is read from the environment and is never returned by health endpoints. Keep credentials in your deployment secret store, not in source files. PostgreSQL integration tests use a separate, disposable database supplied through `VISION_X_TEST_DATABASE_URL`.

Production build:

```bash
npm run build
```

## ESP32 Firmware Setup

The firmware foundation is located in `firmware/esp32/` and configured for PlatformIO (`esp32dev`, Arduino framework, 115200 baud).

To build with PlatformIO (when PlatformIO CLI is installed):

```bash
cd firmware/esp32
pio run
```

The current Part 11 firmware implements the four-actuator control path, bounded serial-frame parsing, and safety-gated PWM updates. At startup, servo outputs are initialized to zero; motion remains disabled until the controller's calibration, handshake, emergency-stop, and explicit-enable requirements are satisfied. The PlatformIO build verifies the firmware target compiles, but does not verify physical ESP32, servo, emergency-stop wiring, or motor operation.

## Testing Commands

Run backend tests from the `backend/` directory:

```bash
cd backend
python -m pytest -v
```

Run dashboard checks from `dashboard/`:

```bash
npm ci
npm run lint
npx tsc --noEmit
npm run build
```

Run the optional Streamlit interface smoke test from the repository root after installing its requirements:

```powershell
python -m pip install -r dashboard/streamlit-requirements.txt "pytest>=8,<9"
python -m pytest dashboard/tests/test_streamlit_app.py -q
```
