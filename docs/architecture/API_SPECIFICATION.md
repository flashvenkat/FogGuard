# API Specification — FogGuard (`/api/v1`)

Interactive OpenAPI/Swagger documentation is served locally at `/docs` and `/openapi.json` when running FastAPI.

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/health` | Service health, storage backend, and algorithm version |
| `GET` | `/api/v1/stations` | Supported Indian railway junction metadata |
| `GET` | `/api/v1/weather?station=CNB` | Current & hourly visibility snapshot from Open-Meteo / demo fixture |
| `GET` | `/api/v1/demo/scenarios` | List the 6 deterministic synthetic demonstration scenarios |
| `POST` | `/api/v1/demo/scenarios/{scenarioId}/start` | Create and assess a journey from a demo scenario |
| `POST` | `/api/v1/demo/scenarios/{scenarioId}/advance` | Advance demo delay step and reassess risk/alerts |
| `POST` | `/api/v1/journeys` | Create a manual or demo connecting journey |
| `GET` | `/api/v1/journeys/{journeyId}` | Retrieve journey, latest assessment, alternatives, and alerts |
| `PATCH` | `/api/v1/journeys/{journeyId}` | Update delays, transfer/mobility time, or monitoring flag |
| `POST` | `/api/v1/journeys/{journeyId}/assess` | Re-run risk & weather assessment |
| `GET` | `/api/v1/journeys/{journeyId}/alternatives` | Retrieve ranked schedule-based alternatives |
| `POST` | `/api/v1/journeys/{journeyId}/monitoring` | Enable/disable monitoring and notification preferences |
| `GET` | `/api/v1/journeys/{journeyId}/alerts` | List deduplicated alert history |
| `POST` | `/api/v1/monitoring/run` | Manual trigger for the EventBridge monitoring sweep |
