from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.models.schemas import (
    ConfidenceLevel,
    FreshnessLevel,
    JourneyCreateRequest,
    JourneyRecord,
    NotificationPreferences,
    RiskLevel,
    SourceMetadata,
    SourceType,
    TrainLegInput,
    VisibilityCategory,
    WeatherSnapshot,
)
from app.notifications.engine import NotificationEngine
from app.providers.railway import DemoRailwayProvider
from app.repositories.storage import MemoryRepository
from app.risk_engine.engine import assess_connection_risk
from app.services.alternatives import find_alternative_journeys

IST = ZoneInfo("Asia/Kolkata")


def _make_journey(
    arr_ist: datetime,
    dep_ist: datetime,
    inc_delay: int | None = 0,
    onw_delay: int = 0,
    updated_ago_min: int | None = 5,
    transfer_min: int = 20,
    mobility_min: int = 0,
    now_utc: datetime | None = None,
) -> JourneyRecord:
    now = now_utc or datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
    updated_at = (
        now - timedelta(minutes=updated_ago_min)
        if updated_ago_min is not None
        else None
    )
    return JourneyRecord(
        journeyId="jrn-test-001",
        ownerId="tester",
        origin="NDLS",
        destination="BSB",
        connectingStation="CNB",
        travelDate="2026-12-20",
        incomingTrain=TrainLegInput(
            trainNumber="90101",
            trainName="Test Incoming",
            scheduledTime=arr_ist,
            reportedDelayMinutes=inc_delay,
            delayUpdatedAt=updated_at,
        ),
        onwardTrain=TrainLegInput(
            trainNumber="90201",
            trainName="Test Onward",
            scheduledTime=dep_ist,
            reportedDelayMinutes=onw_delay,
            delayUpdatedAt=now,
        ),
        requiredTransferMinutes=transfer_min,
        mobilityExtraMinutes=mobility_min,
        platformUncertaintyMinutes=0,
        sourceMode="MANUAL",
        createdAtUtc=now,
        updatedAtUtc=now,
        expiresAtEpoch=int((now + timedelta(days=1)).timestamp()),
    )


def _clear_weather(now_utc: datetime) -> WeatherSnapshot:
    return WeatherSnapshot(
        stationCode="CNB",
        stationName="Kanpur Central",
        visibilityMeters=4000,
        weatherCode=1,
        weatherLabel="Mainly clear",
        temperatureC=12.0,
        humidityPct=65.0,
        dewPointC=5.5,
        windSpeedKmh=7.0,
        forecastTimestamp=now_utc,
        sourceMetadata=SourceMetadata(
            source="Open-Meteo",
            sourceType=SourceType.LIVE,
            observedAt=now_utc,
            retrievedAt=now_utc,
            isSimulated=False,
            freshness=FreshnessLevel.RECENT,
            ageMinutes=0.0,
        ),
    )


def test_positive_buffer_low_risk_high_confidence():
    now = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 6, 30, tzinfo=IST)
    dep = datetime(2026, 12, 20, 8, 15, tzinfo=IST)
    j = _make_journey(arr, dep, inc_delay=10, updated_ago_min=4, now_utc=now)
    res = assess_connection_risk(j, _clear_weather(now), now_utc=now)

    assert res.riskLevel == RiskLevel.LOW
    assert res.confidenceLevel == ConfidenceLevel.HIGH
    assert res.nominalBufferMinutes == 75
    assert res.conservativeBufferMinutes == 65


def test_negative_buffer_critical_risk():
    now = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 6, 30, tzinfo=IST)
    dep = datetime(2026, 12, 20, 7, 30, tzinfo=IST)
    j = _make_journey(arr, dep, inc_delay=55, updated_ago_min=3, now_utc=now)
    res = assess_connection_risk(j, _clear_weather(now), now_utc=now)

    assert res.nominalBufferMinutes == -15
    assert res.riskLevel == RiskLevel.CRITICAL
    assert res.confidenceLevel == ConfidenceLevel.HIGH


def test_midnight_crossing_utc_ist_accuracy():
    now = datetime(2026, 12, 20, 18, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 23, 40, tzinfo=IST)
    dep = datetime(2026, 12, 21, 0, 55, tzinfo=IST)
    j = _make_journey(arr, dep, inc_delay=25, updated_ago_min=5, now_utc=now)
    res = assess_connection_risk(j, _clear_weather(now), now_utc=now)

    # 23:40 + 25m = 00:05 next day; dep 00:55 - 00:05 - 20m = 30m nominal
    assert res.nominalBufferMinutes == 30
    assert res.effectiveArrivalUtc < res.onwardDepartureUtc


def test_missing_incoming_delay_returns_unknown_and_insufficient_data():
    now = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 6, 30, tzinfo=IST)
    dep = datetime(2026, 12, 20, 8, 30, tzinfo=IST)
    j = _make_journey(arr, dep, inc_delay=None, updated_ago_min=None, now_utc=now)
    res = assess_connection_risk(j, _clear_weather(now), now_utc=now)

    assert res.riskLevel == RiskLevel.UNKNOWN
    assert res.confidenceLevel == ConfidenceLevel.INSUFFICIENT_DATA


def test_stale_data_reduces_confidence_and_adds_warning():
    now = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 6, 30, tzinfo=IST)
    dep = datetime(2026, 12, 20, 8, 30, tzinfo=IST)
    j = _make_journey(arr, dep, inc_delay=15, updated_ago_min=50, now_utc=now)
    res = assess_connection_risk(j, _clear_weather(now), now_utc=now)

    assert res.railwaySourceMetadata.freshness == FreshnessLevel.STALE
    assert res.confidenceLevel == ConfidenceLevel.LOW
    assert any("stale" in w.lower() for w in res.dataQualityWarnings)


def test_weather_unavailable_degrades_gracefully():
    now = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 6, 30, tzinfo=IST)
    dep = datetime(2026, 12, 20, 8, 30, tzinfo=IST)
    j = _make_journey(arr, dep, inc_delay=10, updated_ago_min=5, now_utc=now)
    res = assess_connection_risk(j, weather=None, now_utc=now)

    assert res.fogAssessment.visibilityCategory == VisibilityCategory.UNAVAILABLE
    assert res.riskLevel == RiskLevel.LOW
    assert res.confidenceLevel == ConfidenceLevel.MEDIUM


def test_onward_train_delay_increases_buffer():
    now = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 6, 30, tzinfo=IST)
    dep = datetime(2026, 12, 20, 7, 30, tzinfo=IST)
    j = _make_journey(arr, dep, inc_delay=40, onw_delay=30, updated_ago_min=5, now_utc=now)
    res = assess_connection_risk(j, _clear_weather(now), now_utc=now)

    # Effective arr 07:10, effective dep 08:00, transfer 20m -> 30m nominal
    assert res.nominalBufferMinutes == 30


def test_mobility_extra_time_reduces_buffer():
    now = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 6, 30, tzinfo=IST)
    dep = datetime(2026, 12, 20, 7, 30, tzinfo=IST)
    j = _make_journey(arr, dep, inc_delay=0, mobility_min=25, updated_ago_min=5, now_utc=now)
    res = assess_connection_risk(j, _clear_weather(now), now_utc=now)

    # 60m gap - (20 + 25) = 15m
    assert res.requiredTransferMinutes == 45
    assert res.nominalBufferMinutes == 15


def test_alternative_ranking_is_deterministic():
    now = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 5, 45, tzinfo=IST)
    dep = datetime(2026, 12, 20, 7, 10, tzinfo=IST)
    j = _make_journey(arr, dep, inc_delay=95, updated_ago_min=5, now_utc=now)
    res = assess_connection_risk(j, _clear_weather(now), now_utc=now)

    alts = find_alternative_journeys(j, res, DemoRailwayProvider(), now_utc=now)
    assert len(alts) >= 2
    assert alts[0].arrivalUtc <= alts[1].arrivalUtc
    assert all("availability not verified" in a.availabilityLabel.lower() for a in alts)


def test_alert_deduplication_and_cooldown():
    repo = MemoryRepository()
    engine = NotificationEngine(repo)
    now = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 6, 30, tzinfo=IST)
    dep = datetime(2026, 12, 20, 7, 30, tzinfo=IST)
    j = _make_journey(arr, dep, inc_delay=55, updated_ago_min=3, now_utc=now)
    asmt = assess_connection_risk(j, _clear_weather(now), now_utc=now)
    prefs = NotificationPreferences(journeyId=j.journeyId, cooldownMinutes=30)

    a1 = engine.evaluate_and_notify(j, None, asmt, prefs, now_utc=now)
    a2 = engine.evaluate_and_notify(j, None, asmt, prefs, now_utc=now)
    assert a1 is not None
    assert a2 is None  # Deduplicated within same minute/cooldown
