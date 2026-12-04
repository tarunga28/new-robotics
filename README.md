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

From the `dashboard/` directory:

```bash
cd dashboard
npm install
```

## Frontend Startup

Development server:

```bash
npm run dev
```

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

In Part 1, the firmware only initializes serial output at 115200 baud and keeps all actuator control disabled.

## Testing Commands

Run backend tests from the `backend/` directory:

```bash
cd backend
python -m pytest -v
```
