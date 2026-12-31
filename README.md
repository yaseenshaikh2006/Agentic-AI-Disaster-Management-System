# AntiCalamity — Agentic AI Disaster Management System

An end-to-end disaster intelligence platform built with a **FastAPI** multi-agent backend and a **React (Vite) PWA** frontend, covering prediction, response triage, relief logistics, and **15-year historical disaster replay (2012–2026)** across 12 Mumbai & Thane monitoring sectors.

## Core Architecture (3 Agents)

- **Agent 1 — Prediction & Telemetry (`backend/app/agents/prediction.py`):** Evaluates live **Open-Meteo** weather data across 12 Mumbai/Thane sectors using a deterministic hazard model to output risk scores, alert levels (`NORMAL` / `ADVISORY` / `WARNING` / `CRITICAL`), and danger radii.
- **Agent 2 — Triage (`backend/app/agents/triage.py`):** Processes citizen incident reports (with fallback rules when offline/unconfigured) to classify severity and recommend response assets.
- **Agent 3 — Relief Logistics (`backend/app/agents/relief.py`):** Tracks inventory and shelter capacity, and routes hazard-matched dispatch units.

## Key Features

- **Live Telemetry Audit Strip (`/dashboard`):** Displays the live Open-Meteo sync timestamp and a direct **Raw JSON ↗** link (`/api/telemetry/active-warnings?live=true`) so real-time conditions can be verified independently.
- **15-Year Historical Disaster Replay (`/historical`):** Replays daily Open-Meteo archive records (**2012-01-01 to 2026-12-31**, 5,479 records per sector) through Agent 1's hazard model, with quick-jump buttons for peak extreme events (e.g., `2017-08-29` Mumbai floods, `2021-05-17` Cyclone Tauktae).
- **Citizen Reporting & Map Views (`/report`, `/map`):** Geotagged incident submission and interactive Leaflet mapping.
- **Automated Test Suite (`backend/tests/test_backend.py`):** 16 passing `pytest` tests covering health checks, Agent 1 risk scoring, live telemetry resilience, Agent 2 fallbacks, incident validation, Agent 3 dispatch routing, and historical replay endpoints.

## Running Locally

### Backend (FastAPI)
```bash
cd backend
venv\Scripts\activate
python -m uvicorn app.main:app --reload
```

## Swagger UI: http://127.0.0.1:8000/docs

## Run tests: python -m pytest tests/test_backend.py -v

### Frontend (React + Vite PWA)
```Bash
cd frontend
npm install
npm run dev
```
## App: http://localhost:5173

## Historical Replay: http://localhost:5173/historical

### API Highlights
GET /api/health — System & agent status

GET /api/telemetry/active-warnings?live=true — Live 12-sector hazard evaluation

GET /api/historical/dates — Archive metadata (2012-01-01 to 2026-12-31)

GET /api/historical/replay?date=YYYY-MM-DD — Reconstruct all 12 sectors for any date

GET /api/historical/extreme-events?min_rain_mm=120&limit=8 — Peak recorded events across 15 years

POST /api/incidents/report & GET /api/incidents/ — Incident reporting & listing

GET /api/relief/inventory, GET /api/relief/shelters, POST /api/relief/optimize-dispatch/{incident_id} — Relief logistics
