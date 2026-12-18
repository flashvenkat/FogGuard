# FogGuard — Winter Travel Intelligence

> **Navigate uncertainty. Arrive with confidence.**  
> Built for **AWS Winter Hacks 2026** (WeMakeDevs & AWS Builder Center) by **Majjari Venkata Rushendra Sagar**.

*Disclaimer: FogGuard is an independent educational/hackathon project and is **not** an official Indian Railways, IRCTC, or CRIS/NTES service. It does not guarantee train arrival times, passenger safety, ticket availability, or successful connections.*

## Problem Statement
During winter, dense fog across northern India forces trains to run at restricted speeds, causing cascading delays. Passengers with connecting trains on separate tickets face fragmented status updates, stale delay reports, and no clear way to know whether their transfer buffer remains safe.

## Core Features
- **Deterministic Connection Risk Engine:** Calculates nominal and conservative transfer buffers in canonical UTC (displayed in IST), handling midnight crossings, onward delays, and passenger mobility buffers.
- **Independent Risk & Confidence:** Separates Connection Risk (`LOW`, `MODERATE`, `HIGH`, `CRITICAL`, `UNKNOWN`) from Assessment Confidence (`HIGH`, `MEDIUM`, `LOW`, `INSUFFICIENT_DATA`) based on railway update freshness.
- **Fog & Visibility Context:** Integrates Open-Meteo hourly visibility and WMO fog codes (`45`, `48`) as contextual uncertainty—never fabricating train delays from weather alone.
- **Source Transparency:** Every data point is tagged `LIVE`, `CACHED`, `MANUAL`, `DEMO`, or `UNAVAILABLE` with timestamps.
- **Schedule-Based Alternatives:** Ranks feasible onward alternatives, explicitly labelled *"Schedule-based alternative — availability not verified"*, with official IRCTC links.
- **6 Deterministic Demo Scenarios:** Safe, Tight, Likely Missed, Stale Data, Weather Unavailable, and Midnight Crossing.
- **Multilingual & Accessible UI:** English, Hindi, and Telugu support, plus high-contrast mode and reduced-motion compliance.

## Architecture & AWS Services
```
React + TypeScript + Vite (Amplify target)
        │
        ▼
Amazon API Gateway (HTTP API) ──▶ AWS Lambda (Python 3.12 + FastAPI + Mangum)
                                        │
        ┌───────────────────────────────┼───────────────────────────────┐
        ▼                               ▼                               ▼
Amazon DynamoDB (4 Tables + TTL)  Open-Meteo API (CC-BY 4.0)   Amazon SNS (Alerts)
        ▲
        │
Amazon EventBridge (15-min Scheduled Sweep Lambda)
```

- **Authored in `infrastructure/template.yaml`:** API Gateway HTTP API, 2 Python Lambdas, 4 DynamoDB tables (`PAY_PER_REQUEST` + TTL), EventBridge 15-minute schedule, SNS Topic, and CloudWatch Log Groups (14-day retention).
- **Local Verification:** Fully runnable locally using FastAPI + `MemoryRepository` + Vite dev server.

## Quick Start (Verified Local Commands)

### 1. Backend (Python 3.12 + FastAPI)
```powershell
cd FogGuard\backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```
API docs available at `http://127.0.0.1:8000/docs`.

### 2. Frontend (Node.js + Vite + React)
```powershell
cd FogGuard\frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### 3. Running Tests
```powershell
# Backend unit & API integration tests (14 tests)
cd FogGuard\backend
python -m pytest -v

# Frontend typecheck, build & Vitest
cd FogGuard\frontend
npm run build
npm test
```

## Documentation
- [System Architecture](docs/architecture/SYSTEM_ARCHITECTURE.md)
- [Risk Engine Specification](docs/architecture/RISK_ENGINE_SPECIFICATION.md)
- [API Specification](docs/architecture/API_SPECIFICATION.md)
- [AWS Deployment Guide](docs/architecture/AWS_DEPLOYMENT_GUIDE.md)
- [Cost Estimation](docs/architecture/COST_ESTIMATION.md)
- [Threat Model & Security](docs/security/THREAT_MODEL.md)
- [Known Limitations](KNOWN_LIMITATIONS.md)
- [Demo Guide](DEMO_GUIDE.md)

## License & Attribution
- Licensed under the [MIT License](LICENSE).
- Weather data by [Open-Meteo.com](https://open-meteo.com/) (CC-BY 4.0).
