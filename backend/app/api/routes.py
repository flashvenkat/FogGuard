from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Header, HTTPException, Query

from app.models.schemas import (
    AlertRecord,
    AlternativeJourney,
    DemoScenarioSummary,
    HealthResponse,
    JourneyCreateRequest,
    JourneyDetailResponse,
    JourneyRecord,
    JourneyUpdateRequest,
    MonitoringToggleRequest,
    StationInfo,
    WeatherSnapshot,
)
from app.notifications.engine import NotificationEngine
from app.providers.railway import DemoRailwayProvider, load_stations
from app.providers.weather import OpenMeteoWeatherProvider
from app.repositories.storage import create_repository
from app.services.journey_service import JourneyService

router = APIRouter(prefix="/api/v1")

_repo = create_repository()
_weather_provider = OpenMeteoWeatherProvider()
_notification_engine = NotificationEngine(_repo)
_journey_service = JourneyService(_repo, _weather_provider, _notification_engine)
_demo_provider = DemoRailwayProvider()

# Track advance step index per scenario/journey for deterministic demo progression
_scenario_step_cursor: dict[str, int] = {}


def _resolve_owner(session_token: str | None) -> str:
    cleaned = (session_token or "").strip()
    return cleaned[:64] if cleaned else "anonymous-session"


def _authorize_journey(journey: JourneyRecord, session_token: str | None) -> None:
    caller = _resolve_owner(session_token)
    if journey.ownerId != "anonymous-session" and journey.ownerId != caller:
        raise HTTPException(
            status_code=403,
            detail="Forbidden: journey belongs to a different session",
        )


@router.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        storageBackend=os.getenv("STORAGE_BACKEND", "memory"),
        weatherProvider=os.getenv("WEATHER_PROVIDER", "open_meteo"),
        timestampUtc=datetime.now(timezone.utc),
        details={"algorithmVersion": "1.0.0"},
    )


@router.get("/stations", response_model=list[StationInfo], tags=["Reference"])
async def list_stations() -> list[StationInfo]:
    return load_stations()


@router.get("/weather", response_model=WeatherSnapshot, tags=["Weather"])
async def get_weather(
    station: str = Query(..., min_length=2, max_length=10),
    scenarioId: str | None = Query(default=None),
) -> WeatherSnapshot:
    return await _weather_provider.get_weather_at_station(station, scenario_id=scenarioId)


@router.get("/demo/scenarios", response_model=list[DemoScenarioSummary], tags=["Demo"])
async def list_demo_scenarios() -> list[DemoScenarioSummary]:
    return _demo_provider.list_scenarios()


@router.post("/demo/scenarios/{scenario_id}/start", response_model=JourneyDetailResponse, tags=["Demo"])
async def start_demo_scenario(
    scenario_id: str,
    x_session_token: str | None = Header(default=None),
) -> JourneyDetailResponse:
    req = _demo_provider.build_journey_request_from_scenario(scenario_id)
    if not req:
        raise HTTPException(status_code=404, detail=f"Unknown scenario '{scenario_id}'")
    req.ownerId = _resolve_owner(x_session_token)
    _scenario_step_cursor[scenario_id] = 0
    return await _journey_service.create_journey(req)


@router.post("/demo/scenarios/{scenario_id}/advance", response_model=JourneyDetailResponse, tags=["Demo"])
async def advance_demo_scenario(
    scenario_id: str,
    journeyId: str | None = Query(default=None),
    x_session_token: str | None = Header(default=None),
) -> JourneyDetailResponse:
    raw = _demo_provider.get_scenario_raw(scenario_id)
    if not raw:
        raise HTTPException(status_code=404, detail=f"Unknown scenario '{scenario_id}'")
    steps = raw.get("advanceSteps", [])
    if not steps:
        raise HTTPException(status_code=400, detail="Scenario has no advance steps configured")

    cursor = _scenario_step_cursor.get(scenario_id, 0)
    step = steps[cursor % len(steps)]
    _scenario_step_cursor[scenario_id] = cursor + 1

    now = datetime.now(timezone.utc)
    updated_at = now - timedelta(minutes=step.get("delayUpdatedMinutesAgo", 2))

    if journeyId:
        existing = _repo.get_journey(journeyId)
        if not existing:
            raise HTTPException(status_code=404, detail=f"Journey '{journeyId}' not found")
        _authorize_journey(existing, x_session_token)
        res = await _journey_service.update_journey(
            journeyId,
            JourneyUpdateRequest(
                incomingDelayMinutes=step["reportedDelayMinutes"],
                incomingDelayUpdatedAt=updated_at,
            ),
        )
        assert res is not None
        return res

    req = _demo_provider.build_journey_request_from_scenario(scenario_id, now_utc=now)
    assert req is not None
    req.ownerId = _resolve_owner(x_session_token)
    req.incomingTrain.reportedDelayMinutes = step["reportedDelayMinutes"]
    req.incomingTrain.delayUpdatedAt = updated_at
    return await _journey_service.create_journey(req)


@router.post("/journeys", response_model=JourneyDetailResponse, status_code=201, tags=["Journeys"])
async def create_journey(
    req: JourneyCreateRequest,
    x_session_token: str | None = Header(default=None),
) -> JourneyDetailResponse:
    if x_session_token:
        req.ownerId = _resolve_owner(x_session_token)
    return await _journey_service.create_journey(req)


@router.get("/journeys/{journey_id}", response_model=JourneyDetailResponse, tags=["Journeys"])
async def get_journey(
    journey_id: str,
    x_session_token: str | None = Header(default=None),
) -> JourneyDetailResponse:
    journey = _repo.get_journey(journey_id)
    if not journey:
        raise HTTPException(status_code=404, detail=f"Journey '{journey_id}' not found")
    _authorize_journey(journey, x_session_token)
    return await _journey_service.assess_and_assemble(journey)


@router.patch("/journeys/{journey_id}", response_model=JourneyDetailResponse, tags=["Journeys"])
async def update_journey(
    journey_id: str,
    patch: JourneyUpdateRequest,
    x_session_token: str | None = Header(default=None),
) -> JourneyDetailResponse:
    journey = _repo.get_journey(journey_id)
    if not journey:
        raise HTTPException(status_code=404, detail=f"Journey '{journey_id}' not found")
    _authorize_journey(journey, x_session_token)
    res = await _journey_service.update_journey(journey_id, patch)
    assert res is not None
    return res


@router.post("/journeys/{journey_id}/assess", response_model=JourneyDetailResponse, tags=["Journeys"])
async def reassess_journey(
    journey_id: str,
    x_session_token: str | None = Header(default=None),
) -> JourneyDetailResponse:
    journey = _repo.get_journey(journey_id)
    if not journey:
        raise HTTPException(status_code=404, detail=f"Journey '{journey_id}' not found")
    _authorize_journey(journey, x_session_token)
    return await _journey_service.assess_and_assemble(journey)


@router.get("/journeys/{journey_id}/alternatives", response_model=list[AlternativeJourney], tags=["Journeys"])
async def get_journey_alternatives(
    journey_id: str,
    x_session_token: str | None = Header(default=None),
) -> list[AlternativeJourney]:
    journey = _repo.get_journey(journey_id)
    if not journey:
        raise HTTPException(status_code=404, detail=f"Journey '{journey_id}' not found")
    _authorize_journey(journey, x_session_token)
    detail = await _journey_service.assess_and_assemble(journey)
    return detail.alternatives


@router.post("/journeys/{journey_id}/monitoring", response_model=JourneyDetailResponse, tags=["Monitoring"])
async def toggle_monitoring(
    journey_id: str,
    req: MonitoringToggleRequest,
    x_session_token: str | None = Header(default=None),
) -> JourneyDetailResponse:
    journey = _repo.get_journey(journey_id)
    if not journey:
        raise HTTPException(status_code=404, detail=f"Journey '{journey_id}' not found")
    _authorize_journey(journey, x_session_token)
    res = await _journey_service.toggle_monitoring(journey_id, req)
    assert res is not None
    return res


@router.get("/journeys/{journey_id}/alerts", response_model=list[AlertRecord], tags=["Monitoring"])
async def get_journey_alerts(
    journey_id: str,
    x_session_token: str | None = Header(default=None),
) -> list[AlertRecord]:
    journey = _repo.get_journey(journey_id)
    if not journey:
        raise HTTPException(status_code=404, detail=f"Journey '{journey_id}' not found")
    _authorize_journey(journey, x_session_token)
    return _repo.list_alerts(journey_id)


@router.post("/monitoring/run", response_model=list[AlertRecord], tags=["Monitoring"])
async def trigger_monitoring_run(
    x_session_token: str | None = Header(default=None),
) -> list[AlertRecord]:
    """Manual trigger simulating the scheduled EventBridge monitoring sweep, scoped to caller session."""
    caller = _resolve_owner(x_session_token)
    all_alerts = await _journey_service.refresh_all_monitored()
    return [
        a
        for a in all_alerts
        if (j := _repo.get_journey(a.journeyId)) is not None and j.ownerId == caller
    ]
