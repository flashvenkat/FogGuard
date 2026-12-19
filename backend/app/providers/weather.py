from __future__ import annotations

import os
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from app.models.schemas import FreshnessLevel, SourceMetadata, SourceType, WeatherSnapshot
from app.providers.railway import DemoRailwayProvider, get_station_by_code
from app.risk_engine.fog import WMO_LABELS, compute_weather_freshness


class WeatherProvider(ABC):
    @abstractmethod
    async def get_weather_at_station(
        self, station_code: str, scenario_id: str | None = None
    ) -> WeatherSnapshot:
        raise NotImplementedError


class OpenMeteoWeatherProvider(WeatherProvider):
    """Live Open-Meteo weather provider with caching and explicit unavailability handling."""

    def __init__(self, cache_ttl_seconds: int = 900) -> None:
        self.base_url = os.getenv(
            "OPEN_METEO_BASE_URL", "https://api.open-meteo.com/v1/forecast"
        )
        self.cache_ttl_seconds = cache_ttl_seconds
        self._cache: dict[str, tuple[datetime, WeatherSnapshot]] = {}
        self._demo = DemoRailwayProvider()

    def _unavailable_snapshot(
        self, station_code: str, station_name: str, reason: str, now_utc: datetime
    ) -> WeatherSnapshot:
        return WeatherSnapshot(
            stationCode=station_code,
            stationName=station_name,
            weatherLabel="Unavailable",
            sourceMetadata=SourceMetadata(
                source="Open-Meteo",
                sourceType=SourceType.UNAVAILABLE,
                observedAt=None,
                retrievedAt=now_utc,
                isSimulated=False,
                freshness=FreshnessLevel.UNKNOWN,
                ageMinutes=None,
                qualityNotes=[reason],
            ),
        )

    def _build_demo_fallback(
        self, station_code: str, station_name: str, scenario_raw: dict[str, Any], now_utc: datetime
    ) -> WeatherSnapshot:
        fb = scenario_raw.get("fallbackWeather")
        if fb is None:
            return self._unavailable_snapshot(
                station_code,
                station_name,
                "Scenario simulates weather API unavailability.",
                now_utc,
            )
        obs_at = now_utc - timedelta(minutes=fb.get("observedMinutesAgo", 5))
        freshness, age_min = compute_weather_freshness(obs_at, now_utc)
        wmo = fb.get("weatherCode")
        return WeatherSnapshot(
            stationCode=station_code,
            stationName=station_name,
            visibilityMeters=fb.get("visibilityMeters"),
            weatherCode=wmo,
            weatherLabel=WMO_LABELS.get(wmo, "Fog / Winter Haze") if wmo is not None else "Unknown",
            temperatureC=fb.get("temperatureC"),
            humidityPct=fb.get("humidityPct"),
            dewPointC=fb.get("dewPointC"),
            windSpeedKmh=fb.get("windSpeedKmh"),
            forecastTimestamp=obs_at,
            sourceMetadata=SourceMetadata(
                source="FogGuard Synthetic Weather Fixture",
                sourceType=SourceType.DEMO,
                observedAt=obs_at,
                retrievedAt=now_utc,
                isSimulated=True,
                freshness=freshness,
                ageMinutes=age_min,
                qualityNotes=["Synthetic weather fixture used for deterministic demonstration."],
            ),
        )

    async def get_weather_at_station(
        self, station_code: str, scenario_id: str | None = None
    ) -> WeatherSnapshot:
        now_utc = datetime.now(timezone.utc)
        code = station_code.strip().upper()
        station = get_station_by_code(code)
        station_name = station.name if station else code

        # Deterministic demo scenarios with explicit weather modes
        if scenario_id:
            scenario_raw = self._demo.get_scenario_raw(scenario_id)
            if scenario_raw:
                mode = scenario_raw.get("weatherMode", "live_or_clear")
                if mode in ("unavailable", "dense_fog", "fog_reduced"):
                    return self._build_demo_fallback(code, station_name, scenario_raw, now_utc)

        if not station:
            return self._unavailable_snapshot(
                code, station_name, f"Station '{code}' coordinates not found.", now_utc
            )

        # Check cache and recalculate freshness dynamically
        cached = self._cache.get(code)
        if cached:
            cached_at, snap = cached
            if (now_utc - cached_at).total_seconds() < self.cache_ttl_seconds:
                freshness, age_min = compute_weather_freshness(
                    snap.sourceMetadata.observedAt, now_utc
                )
                meta = snap.sourceMetadata.model_copy(
                    update={
                        "sourceType": SourceType.CACHED,
                        "retrievedAt": now_utc,
                        "freshness": freshness,
                        "ageMinutes": age_min,
                    }
                )
                return snap.model_copy(update={"sourceMetadata": meta})

        # Fetch live from Open-Meteo
        params = {
            "latitude": station.lat,
            "longitude": station.lon,
            "current": "temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m",
            "hourly": "visibility,weather_code,dew_point_2m",
            "forecast_days": 1,
            "timezone": "UTC",
        }
        try:
            async with httpx.AsyncClient(timeout=6.0) as client:
                resp = await client.get(self.base_url, params=params)
                resp.raise_for_status()
                data = resp.json()

            current = data.get("current", {})
            hourly = data.get("hourly", {})
            vis_list = hourly.get("visibility") or []
            dew_list = hourly.get("dew_point_2m") or []
            time_list = hourly.get("time") or []

            obs_str = current.get("time") or (time_list[0] if time_list else None)
            obs_at = (
                datetime.fromisoformat(obs_str).replace(tzinfo=timezone.utc)
                if obs_str
                else now_utc
            )

            # Align hourly index to the current UTC hour rather than always taking index 0
            hour_idx = 0
            if time_list:
                target_hour = obs_at.strftime("%Y-%m-%dT%H:00")
                if target_hour in time_list:
                    hour_idx = time_list.index(target_hour)

            visibility_m = (
                float(vis_list[hour_idx])
                if hour_idx < len(vis_list) and vis_list[hour_idx] is not None
                else None
            )
            dew_c = (
                float(dew_list[hour_idx])
                if hour_idx < len(dew_list) and dew_list[hour_idx] is not None
                else None
            )
            wmo = current.get("weather_code")
            freshness, age_min = compute_weather_freshness(obs_at, now_utc)
            notes = [
                "Model-derived current & hourly forecast from Open-Meteo (CC-BY 4.0); represents current station conditions, not guaranteed arrival-time weather."
            ]
            if visibility_m is None:
                notes.append("Visibility field was not returned for this grid cell.")

            snap = WeatherSnapshot(
                stationCode=code,
                stationName=station_name,
                visibilityMeters=visibility_m,
                weatherCode=wmo,
                weatherLabel=WMO_LABELS.get(wmo, "Observed") if wmo is not None else "Observed",
                temperatureC=current.get("temperature_2m"),
                humidityPct=current.get("relative_humidity_2m"),
                dewPointC=dew_c,
                windSpeedKmh=current.get("wind_speed_10m"),
                forecastTimestamp=obs_at,
                sourceMetadata=SourceMetadata(
                    source="Open-Meteo",
                    sourceType=SourceType.LIVE,
                    observedAt=obs_at,
                    retrievedAt=now_utc,
                    isSimulated=False,
                    freshness=freshness,
                    ageMinutes=age_min,
                    qualityNotes=notes,
                ),
            )
            self._cache[code] = (now_utc, snap)
            return snap
        except Exception as exc:
            # If scenario has fallback, label clearly; otherwise return UNAVAILABLE
            if scenario_id:
                scenario_raw = self._demo.get_scenario_raw(scenario_id)
                if scenario_raw and scenario_raw.get("fallbackWeather"):
                    return self._build_demo_fallback(code, station_name, scenario_raw, now_utc)
            return self._unavailable_snapshot(
                code,
                station_name,
                f"Live Open-Meteo request failed ({type(exc).__name__}); weather unavailable.",
                now_utc,
            )
