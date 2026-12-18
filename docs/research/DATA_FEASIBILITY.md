# Data Feasibility & Legal Compliance — FogGuard

## 1. Railway Data Strategy
- **Finding:** Indian Railways (CRIS/NTES) does not offer a free, open public REST API for independent student projects. Scraping NTES or third-party apps violates terms of service and access controls.
- **Decision:** FogGuard implements a clean **Provider Abstraction** (`RailwayProvider` interface):
  1. `DemoRailwayProvider`: 6 deterministic, explicitly labelled synthetic scenarios (A–F) covering Safe, Tight, Likely Missed, Stale Data, Weather Unavailable, and Midnight Crossing.
  2. `ManualRailwayProvider`: Allows any passenger to input real train numbers, scheduled times, and the latest reported delay they observe on official NTES/RailOne, and immediately compute connection risk, transfer buffers, and alternatives.
  3. `LicensedRailwayProvider` (Interface stub): Ready for B2B NTES/IRCTC API credentials if authorized in the future.

## 2. Weather & Visibility Data Strategy
- **Finding:** Open-Meteo (`https://api.open-meteo.com/v1/forecast`) provides free non-commercial access under CC-BY 4.0 with no API key required, including hourly `visibility` (in meters, capped ~24,000 m), `weather_code` (WMO 45/48 for fog/rime fog), `temperature_2m`, `relative_humidity_2m`, `dew_point_2m`, and `wind_speed_10m`.
- **Fallback:** If Open-Meteo is unreachable or rate-limited, FogGuard gracefully degrades to an explicit `UNAVAILABLE` or clearly labelled `CACHED`/`DEMO` fallback fixture without blocking the core railway risk calculation.
