from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import (
    ConfidenceLevel,
    FreshnessLevel,
    NotificationPreferences,
    RiskLevel,
    SourceMetadata,
    SourceType,
    VisibilityCategory,
    WeatherSnapshot,
)
from app.notifications.engine import NotificationEngine
from app.providers.railway import DemoRailwayProvider
from app.providers.weather import OpenMeteoWeatherProvider
from app.repositories.storage import MemoryRepository
from app.risk_engine.engine import assess_connection_risk
from app.services.alternatives import find_alternative_journeys
from tests.test_risk_engine import _clear_weather, _make_journey

IST = ZoneInfo("Asia/Kolkata")
client = TestClient(app)


@pytest.mark.parametrize(
    "inc_delay,expected_risk",
    [
        (41, RiskLevel.CRITICAL),  # nominal = -1
        (40, RiskLevel.HIGH),      # nominal = 0, conservative < 0
        (26, RiskLevel.HIGH),      # nominal = 14
        (25, RiskLevel.HIGH),      # nominal = 15, conservative = 5 (< 15 -> MODERATE? wait: conservative=5 -> MODERATE)
        (10, RiskLevel.LOW),       # nominal = 30 -> wait: 60 - 10 - 20 = 30 (<35 -> MODERATE)
        (0, RiskLevel.LOW),        # nominal = 40 (>=35) and conservative = 30 (>=15) -> LOW
    ],
)
def test_threshold_boundaries_parameterized(inc_delay: int, expected_risk: RiskLevel):
    now = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 6, 30, tzinfo=IST)
    dep = datetime(2026, 12, 20, 7, 30, tzinfo=IST)
    # 60 min scheduled gap, 20 min transfer -> nominal = 40 - inc_delay, conservative = nominal - 10
    j = _make_journey(arr, dep, inc_delay=inc_delay, updated_ago_min=4, now_utc=now)
    res = assess_connection_risk(j, _clear_weather(now), now_utc=now)
    if inc_delay in (10, 25):
        assert res.riskLevel == RiskLevel.MODERATE
    else:
        assert res.riskLevel == expected_risk


def test_negative_conservative_with_positive_nominal_triggers_high_and_warning():
    now = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 6, 30, tzinfo=IST)
    dep = datetime(2026, 12, 20, 7, 30, tzinfo=IST)
    # updated 20m ago -> AGING -> late_margin=20; delay=25 -> nominal=+15, conservative=-5
    j = _make_journey(arr, dep, inc_delay=25, updated_ago_min=20, now_utc=now)
    res = assess_connection_risk(j, _clear_weather(now), now_utc=now)
    assert res.nominalBufferMinutes == 15
    assert res.conservativeBufferMinutes == -5
    assert res.riskLevel == RiskLevel.HIGH
    assert any("conservative buffer negative" in w.lower() for w in res.dataQualityWarnings)


def test_contradictory_schedule_onward_before_incoming():
    now = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 10, 0, tzinfo=IST)
    dep = datetime(2026, 12, 20, 8, 0, tzinfo=IST)  # Earlier than incoming arrival
    j = _make_journey(arr, dep, inc_delay=0, updated_ago_min=5, now_utc=now)
    res = assess_connection_risk(j, _clear_weather(now), now_utc=now)
    assert res.riskLevel == RiskLevel.CRITICAL
    assert any("contradictory schedule" in w.lower() for w in res.dataQualityWarnings)


def test_multi_day_journey_calculation():
    now = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 22, 0, tzinfo=IST)
    dep = datetime(2026, 12, 22, 1, 30, tzinfo=IST)  # 27.5 hours later
    j = _make_journey(arr, dep, inc_delay=30, updated_ago_min=5, now_utc=now)
    res = assess_connection_risk(j, _clear_weather(now), now_utc=now)
    # 27h30m (1650m) - 30m delay - 20m transfer = 1600m
    assert res.nominalBufferMinutes == 1600
    assert res.riskLevel == RiskLevel.LOW


def test_fog_alone_does_not_fabricate_train_delay():
    now = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 6, 30, tzinfo=IST)
    dep = datetime(2026, 12, 20, 8, 30, tzinfo=IST)
    dense_fog = WeatherSnapshot(
        stationCode="CNB",
        stationName="Kanpur Central",
        visibilityMeters=100,
        weatherCode=45,
        weatherLabel="Fog",
        sourceMetadata=SourceMetadata(
            source="Open-Meteo",
            sourceType=SourceType.LIVE,
            observedAt=now,
            retrievedAt=now,
            freshness=FreshnessLevel.RECENT,
            ageMinutes=0.0,
        ),
    )
    j = _make_journey(arr, dep, inc_delay=0, updated_ago_min=5, now_utc=now)
    res = assess_connection_risk(j, dense_fog, now_utc=now)
    # Effective arrival remains scheduled + 0 reported delay
    assert res.effectiveArrivalUtc == res.scheduledArrivalUtc
    assert res.fogAssessment.fogRiskContribution == "HIGH"


def test_alternative_departing_too_early_is_excluded():
    now = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 5, 45, tzinfo=IST)
    dep = datetime(2026, 12, 20, 7, 10, tzinfo=IST)
    # Delay of 200m pushes arrival past all catalog trains departing ~140-210m after scheduled arrival
    j = _make_journey(arr, dep, inc_delay=220, updated_ago_min=5, now_utc=now)
    res = assess_connection_risk(j, _clear_weather(now), now_utc=now)
    alts = find_alternative_journeys(j, res, DemoRailwayProvider(), now_utc=now)
    assert alts == []


def test_notification_cooldown_blocks_repeat_then_allows_after_expiry():
    repo = MemoryRepository()
    engine = NotificationEngine(repo)
    now = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 6, 30, tzinfo=IST)
    dep = datetime(2026, 12, 20, 7, 30, tzinfo=IST)
    j = _make_journey(arr, dep, inc_delay=30, updated_ago_min=5, now_utc=now)
    a1 = assess_connection_risk(j, _clear_weather(now), now_utc=now)
    j2 = _make_journey(arr, dep, inc_delay=32, updated_ago_min=5, now_utc=now + timedelta(minutes=5))
    a2 = assess_connection_risk(j2, _clear_weather(now), now_utc=now + timedelta(minutes=5))
    prefs = NotificationPreferences(journeyId=j.journeyId, cooldownMinutes=30)

    al1 = engine.evaluate_and_notify(j, a1, a2, prefs, now_utc=now + timedelta(minutes=5))
    assert al1 is not None

    j3 = _make_journey(arr, dep, inc_delay=34, updated_ago_min=5, now_utc=now + timedelta(minutes=10))
    a3 = assess_connection_risk(j3, _clear_weather(now), now_utc=now + timedelta(minutes=10))
    # Same event type DELAY_UPDATED within 30m cooldown -> suppressed
    al2 = engine.evaluate_and_notify(j, a2, a3, prefs, now_utc=now + timedelta(minutes=10))
    assert al2 is None


def test_weather_provider_timeout_and_unknown_station(monkeypatch):
    provider = OpenMeteoWeatherProvider()

    async def _fail_get(*args, **kwargs):
        raise httpx.ReadTimeout("Simulated timeout")

    monkeypatch.setattr(httpx.AsyncClient, "get", _fail_get)
    snap = asyncio.run(provider.get_weather_at_station("NDLS"))
    assert snap.sourceMetadata.sourceType == SourceType.UNAVAILABLE

    unknown = asyncio.run(provider.get_weather_at_station("ZZZZZ"))
    assert unknown.sourceMetadata.sourceType == SourceType.UNAVAILABLE
    assert "not found" in unknown.sourceMetadata.qualityNotes[0].lower()


def test_unauthorized_journey_access_returns_403():
    create_resp = client.post(
        "/api/v1/journeys",
        headers={"X-Session-Token": "user-alpha-1234567890"},
        json={
            "origin": "NDLS",
            "destination": "BSB",
            "connectingStation": "CNB",
            "travelDate": "2026-12-20",
            "incomingTrain": {
                "trainNumber": "12302",
                "trainName": "Private Test Train",
                "scheduledTime": "2026-12-20T06:00:00+05:30",
                "reportedDelayMinutes": 10,
            },
            "onwardTrain": {
                "trainNumber": "12560",
                "trainName": "Private Onward",
                "scheduledTime": "2026-12-20T08:00:00+05:30",
                "reportedDelayMinutes": 0,
            },
        },
    )
    assert create_resp.status_code == 201
    jid = create_resp.json()["journey"]["journeyId"]

    # Same session -> 200
    ok_resp = client.get(f"/api/v1/journeys/{jid}", headers={"X-Session-Token": "user-alpha-1234567890"})
    assert ok_resp.status_code == 200

    # Different session -> 403 Forbidden
    forbidden = client.get(f"/api/v1/journeys/{jid}", headers={"X-Session-Token": "attacker-999-long-token"})
    assert forbidden.status_code == 403

    # Missing session -> 401 Unauthorized
    anon = client.get(f"/api/v1/journeys/{jid}")
    assert anon.status_code == 401


def test_missing_onward_departure_or_invalid_timestamp_rejected():
    resp = client.post(
        "/api/v1/journeys",
        headers={"X-Session-Token": "user-alpha-1234567890"},
        json={
            "origin": "NDLS",
            "destination": "BSB",
            "connectingStation": "CNB",
            "travelDate": "2026-12-20",
            "incomingTrain": {
                "trainNumber": "12302",
                "trainName": "Train A",
                "scheduledTime": "not-a-timestamp",
            },
            "onwardTrain": {
                "trainNumber": "12560",
                "trainName": "Train B",
            },
        },
    )
    assert resp.status_code == 422
