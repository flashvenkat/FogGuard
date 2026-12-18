from __future__ import annotations

from datetime import datetime, timezone
from app.models.schemas import (
    FogAssessment,
    FreshnessLevel,
    SourceMetadata,
    SourceType,
    VisibilityCategory,
    WeatherSnapshot,
)

WMO_LABELS: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    80: "Rain showers",
    95: "Thunderstorm",
}


def classify_visibility(visibility_meters: float | None) -> VisibilityCategory:
    """Classify meteorological visibility in meters into FogGuard categories."""
    if visibility_meters is None:
        return VisibilityCategory.UNAVAILABLE
    if visibility_meters < 200:
        return VisibilityCategory.VERY_POOR
    if visibility_meters < 1000:
        return VisibilityCategory.POOR
    if visibility_meters < 2000:
        return VisibilityCategory.REDUCED
    return VisibilityCategory.GOOD


def compute_weather_freshness(observed_at: datetime | None, now_utc: datetime) -> tuple[FreshnessLevel, float | None]:
    if observed_at is None:
        return FreshnessLevel.UNKNOWN, None
    obs = observed_at.astimezone(timezone.utc) if observed_at.tzinfo else observed_at.replace(tzinfo=timezone.utc)
    age_minutes = max(0.0, (now_utc - obs).total_seconds() / 60.0)
    if age_minutes <= 60:
        return FreshnessLevel.RECENT, round(age_minutes, 1)
    if age_minutes <= 180:
        return FreshnessLevel.AGING, round(age_minutes, 1)
    return FreshnessLevel.STALE, round(age_minutes, 1)


def assess_fog(weather: WeatherSnapshot | None, now_utc: datetime | None = None) -> FogAssessment:
    """Interpret weather visibility as a contextual travel disruption factor without fabricating train delays."""
    now = now_utc or datetime.now(timezone.utc)
    if weather is None or weather.sourceMetadata.sourceType == SourceType.UNAVAILABLE:
        meta = SourceMetadata(
            source=weather.sourceMetadata.source if weather else "Open-Meteo",
            sourceType=SourceType.UNAVAILABLE,
            observedAt=None,
            retrievedAt=now,
            isSimulated=False,
            freshness=FreshnessLevel.UNKNOWN,
            ageMinutes=None,
            qualityNotes=["Weather visibility data is currently unavailable."],
        )
        return FogAssessment(
            visibilityCategory=VisibilityCategory.UNAVAILABLE,
            visibilityKm=None,
            fogRiskContribution="UNKNOWN",
            forecastTrend="Unavailable",
            summary="Weather visibility data is missing; connection risk relies on railway schedule and delay inputs.",
            sourceMetadata=meta,
        )

    cat = classify_visibility(weather.visibilityMeters)
    vis_km = round(weather.visibilityMeters / 1000.0, 2) if weather.visibilityMeters is not None else None
    is_fog_code = weather.weatherCode in (45, 48)

    if cat == VisibilityCategory.VERY_POOR or (is_fog_code and (weather.visibilityMeters or 9999) < 200):
        contribution = "HIGH"
        trend = "Dense fog / very low visibility (< 200 m)"
        summary = (
            f"Very poor visibility ({weather.visibilityMeters:.0f} m). "
            "Dense fog may increase arrival uncertainty on northern rail corridors."
        )
    elif cat == VisibilityCategory.POOR or is_fog_code:
        contribution = "MODERATE"
        vis_str = f"{weather.visibilityMeters:.0f} m" if weather.visibilityMeters is not None else "foggy conditions"
        trend = f"Fog / poor visibility ({vis_str})"
        summary = (
            f"Poor visibility ({vis_str}). "
            "Fog may contribute to speed restrictions; monitor railway updates closely."
        )
    elif cat == VisibilityCategory.REDUCED:
        contribution = "LOW"
        trend = "Moderately reduced visibility (1–2 km)"
        summary = f"Reduced visibility ({vis_km:.2f} km). Minor fog caution advised."
    elif cat == VisibilityCategory.GOOD:
        contribution = "NONE"
        trend = "Clear / good visibility (>= 2 km)"
        summary = f"Good visibility ({vis_km:.2f} km). Weather is unlikely to add fog disruption."
    else:
        contribution = "UNKNOWN"
        trend = "Visibility metric missing"
        summary = "Weather observation lacked visibility distance; fog impact cannot be determined."

    return FogAssessment(
        visibilityCategory=cat,
        visibilityKm=vis_km,
        fogRiskContribution=contribution,
        forecastTrend=trend,
        summary=summary,
        sourceMetadata=weather.sourceMetadata,
    )
