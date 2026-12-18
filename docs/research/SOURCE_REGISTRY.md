# Source Registry — FogGuard

| Source Name | Category | URL | License / Terms | Auth | Rate Limits / Cost | Key Fields | Freshness | MVP Suitability |
|---|---|---|---|---|---|---|---|---|
| **Open-Meteo Forecast API** | Weather & Visibility | https://api.open-meteo.com/v1/forecast | CC-BY 4.0 (Non-commercial free tier; attribution required: "Weather data by Open-Meteo.com") | None | 10,000 calls/day free | `visibility` (m), `weather_code` (WMO), `temperature_2m`, `relative_humidity_2m`, `dew_point_2m`, `wind_speed_10m` | Hourly forecast + current | **YES (Primary Live Weather)** |
| **NTES / CRIS** | Official Indian Railways Live Status | https://enquiry.indianrail.gov.in | Proprietary; no open free public REST API | B2B / Partner license only | Restricted | Live delay, last station, rescheduled/cancelled flags | Near real-time | **NO (No public API; use Manual + Demo providers)** |
| **FogGuard Demo Dataset** | Synthetic Scenarios | `data/demo/scenarios.json` | MIT (Project-owned) | None | Unlimited | 6 deterministic winter connection scenarios (A–F) | Instant / Deterministic | **YES (Demo Mode)** |
| **FogGuard Station Registry** | Station Coordinates | `data/stations/stations.json` | MIT (Project-owned) | None | Unlimited | Station code, name, lat/lon, transfer baseline mins | Static | **YES (Core Lookup)** |
| **Manual User Entry** | Passenger Input | In-app form | User-provided | None | Unlimited | Train numbers, scheduled times, reported delay, update age | User-entered | **YES (Live Journey Mode)** |
