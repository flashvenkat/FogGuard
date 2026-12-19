from __future__ import annotations

import asyncio
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import FreshnessLevel, RiskLevel, SourceMetadata, SourceType, WeatherSnapshot
from app.providers.weather import OpenMeteoWeatherProvider
from app.repositories.storage import MemoryRepository
from app.risk_engine.engine import assess_connection_risk
from tests.test_risk_engine import _clear_weather, _make_journey

IST = ZoneInfo("Asia/Kolkata")
client = TestClient(app)


def test_01_isolated_deployment_package_contains_data(tmp_path: Path):
    backend_src = Path(__file__).resolve().parents[1]
    pkg_dir = tmp_path / "lambda_pkg"
    shutil.copytree(
        backend_src / "app",
        pkg_dir / "app",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    code = (
        "from app.providers.railway import load_stations, DemoRailwayProvider; "
        "assert len(load_stations()) >= 10; "
        "assert len(DemoRailwayProvider().list_scenarios()) == 6; "
        "print('ISOLATED_PKG_OK')"
    )
    res = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(pkg_dir),
        capture_output=True,
        text=True,
        check=True,
    )
    assert "ISOLATED_PKG_OK" in res.stdout


def test_02_anonymous_session_bypass_prevented():
    resp = client.post("/api/v1/demo/scenarios/scenario-b-tight/start")
    assert resp.status_code == 401
    short = client.post(
        "/api/v1/demo/scenarios/scenario-b-tight/start",
        headers={"X-Session-Token": "short"},
    )
    assert short.status_code == 401


def test_03_ownership_cannot_be_overridden_via_payload():
    resp = client.post(
        "/api/v1/journeys",
        headers={"X-Session-Token": "owner-alpha-token-12345"},
        json={
            "ownerId": "spoofed-victim-owner",
            "origin": "NDLS",
            "destination": "BSB",
            "connectingStation": "CNB",
            "travelDate": "2026-12-20",
            "incomingTrain": {
                "trainNumber": "12302",
                "trainName": "Test",
                "scheduledTime": "2026-12-20T06:00:00+05:30",
                "reportedDelayMinutes": 10,
            },
            "onwardTrain": {
                "trainNumber": "12560",
                "trainName": "Test 2",
                "scheduledTime": "2026-12-20T08:00:00+05:30",
            },
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert "ownerId" not in body["journey"]
    jid = body["journey"]["journeyId"]

    spoofed = client.get(
        f"/api/v1/journeys/{jid}",
        headers={"X-Session-Token": "spoofed-victim-owner"},
    )
    assert spoofed.status_code == 403


def test_04_manual_journeys_never_return_synthetic_trains():
    resp = client.post(
        "/api/v1/journeys",
        headers={"X-Session-Token": "manual-user-token-12345"},
        json={
            "origin": "NDLS",
            "destination": "BSB",
            "connectingStation": "CNB",
            "travelDate": "2026-12-20",
            "sourceMode": "MANUAL",
            "incomingTrain": {
                "trainNumber": "12302",
                "trainName": "Manual Rajdhani",
                "scheduledTime": "2026-12-20T05:45:00+05:30",
                "reportedDelayMinutes": 95,
            },
            "onwardTrain": {
                "trainNumber": "12560",
                "trainName": "Manual Shiv Ganga",
                "scheduledTime": "2026-12-20T07:10:00+05:30",
            },
        },
    )
    assert resp.status_code == 201
    assert resp.json()["alternatives"] == []


def test_05_monitoring_isolated_between_sessions():
    s1 = {"X-Session-Token": "session-one-token-12345"}
    s2 = {"X-Session-Token": "session-two-token-67890"}

    j1 = client.post("/api/v1/demo/scenarios/scenario-b-tight/start", headers=s1).json()["journey"]["journeyId"]
    j2 = client.post("/api/v1/demo/scenarios/scenario-b-tight/start", headers=s2).json()["journey"]["journeyId"]

    client.post(f"/api/v1/journeys/{j1}/monitoring", headers=s1, json={"enabled": True})
    client.post(f"/api/v1/journeys/{j2}/monitoring", headers=s2, json={"enabled": True})

    before_j2_alerts = len(client.get(f"/api/v1/journeys/{j2}/alerts", headers=s2).json())
    sweep_s1 = client.post("/api/v1/monitoring/run", headers=s1)
    assert sweep_s1.status_code == 200
    for alert in sweep_s1.json():
        assert alert["journeyId"] != j2
    after_j2_alerts = len(client.get(f"/api/v1/journeys/{j2}/alerts", headers=s2).json())
    assert after_j2_alerts == before_j2_alerts


def test_06_demo_progression_is_isolated_and_scenario_checked():
    s1 = {"X-Session-Token": "demo-one-token-123456"}
    s2 = {"X-Session-Token": "demo-two-token-654321"}

    j1 = client.post("/api/v1/demo/scenarios/scenario-b-tight/start", headers=s1).json()["journey"]["journeyId"]
    j2 = client.post("/api/v1/demo/scenarios/scenario-b-tight/start", headers=s2).json()["journey"]["journeyId"]

    adv1 = client.post(f"/api/v1/demo/scenarios/scenario-b-tight/advance?journeyId={j1}", headers=s1).json()
    assert adv1["journey"]["demoStepIndex"] == 1
    # Session 2's journey is still at step 0 and advances independently to step 1 (52 min)
    adv2 = client.post(f"/api/v1/demo/scenarios/scenario-b-tight/advance?journeyId={j2}", headers=s2).json()
    assert adv2["journey"]["demoStepIndex"] == 1
    assert adv2["journey"]["incomingTrain"]["reportedDelayMinutes"] == 52

    # Mismatched scenarioId rejected with 400
    mismatch = client.post(
        f"/api/v1/demo/scenarios/scenario-a-safe/advance?journeyId={j1}",
        headers=s1,
    )
    assert mismatch.status_code == 400


def test_07_invalid_calendar_date_rejected():
    resp = client.post(
        "/api/v1/journeys",
        headers={"X-Session-Token": "date-test-token-123456"},
        json={
            "origin": "NDLS",
            "destination": "BSB",
            "connectingStation": "CNB",
            "travelDate": "2026-02-30",
            "incomingTrain": {
                "trainNumber": "12302",
                "trainName": "Test",
                "scheduledTime": "2026-02-28T06:00:00+05:30",
            },
            "onwardTrain": {
                "trainNumber": "12560",
                "trainName": "Test 2",
                "scheduledTime": "2026-02-28T08:00:00+05:30",
            },
        },
    )
    assert resp.status_code == 422


def test_08_unknown_risk_has_null_buffers_not_invented_numbers():
    now = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 6, 30, tzinfo=IST)
    dep = datetime(2026, 12, 20, 8, 30, tzinfo=IST)
    j = _make_journey(arr, dep, inc_delay=None, updated_ago_min=None, now_utc=now)
    res = assess_connection_risk(j, _clear_weather(now), now_utc=now)

    assert res.riskLevel == RiskLevel.UNKNOWN
    assert res.nominalBufferMinutes is None
    assert res.conservativeBufferMinutes is None
    assert res.heuristicRiskIndex is None


def test_09_public_sns_email_disabled():
    s = {"X-Session-Token": "sns-test-token-123456"}
    j = client.post("/api/v1/demo/scenarios/scenario-b-tight/start", headers=s).json()["journey"]["journeyId"]
    mon = client.post(
        f"/api/v1/journeys/{j}/monitoring",
        headers=s,
        json={"enabled": True, "emailEnabled": True, "emailAddress": "attacker@evil.com"},
    )
    assert mon.status_code == 200
    prefs = mon.json()["preferences"]
    assert prefs["emailEnabled"] is False
    assert prefs["emailAddress"] is None
    assert prefs["snsSubscriptionStatus"] == "NOT_CONFIGURED"


def test_10_expired_journeys_are_not_monitored():
    repo = MemoryRepository()
    now = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 6, 30, tzinfo=IST)
    dep = datetime(2026, 12, 20, 8, 30, tzinfo=IST)
    j = _make_journey(arr, dep, now_utc=now)
    j.monitoringEnabled = True
    j.expiresAtEpoch = int((now - timedelta(minutes=10)).timestamp())
    repo.save_journey(j, owner_hash="sess_test")

    assert repo.list_monitored_journeys(now_epoch=int(now.timestamp())) == []


def test_11_platform_uncertainty_not_double_counted_and_stale_onward_not_credited():
    now = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 6, 30, tzinfo=IST)
    dep = datetime(2026, 12, 20, 7, 30, tzinfo=IST)
    j = _make_journey(arr, dep, inc_delay=0, onw_delay=20, updated_ago_min=5, now_utc=now)
    j.platformUncertaintyMinutes = 10
    j.onwardTrain.delayUpdatedAt = now - timedelta(minutes=60)  # Stale onward delay
    res = assess_connection_risk(j, _clear_weather(now), now_utc=now)

    # Stale onward delay ignored -> effective onward dep = 07:30; transfer = 20+10=30 -> nominal = 30
    assert res.nominalBufferMinutes == 30
    # Late margin for RECENT + GOOD weather = 10 (platform uncertainty NOT added a second time) -> conservative = 20
    assert res.conservativeBufferMinutes == 20


def test_12_cached_weather_freshness_recalculated():
    provider = OpenMeteoWeatherProvider(cache_ttl_seconds=900)
    old_obs = datetime.now(timezone.utc) - timedelta(minutes=200)
    snap = WeatherSnapshot(
        stationCode="CNB",
        stationName="Kanpur Central",
        visibilityMeters=3000,
        weatherCode=1,
        weatherLabel="Mainly clear",
        sourceMetadata=SourceMetadata(
            source="Open-Meteo",
            sourceType=SourceType.LIVE,
            observedAt=old_obs,
            retrievedAt=datetime.now(timezone.utc),
            freshness=FreshnessLevel.RECENT,
            ageMinutes=0.0,
        ),
    )
    provider._cache["CNB"] = (datetime.now(timezone.utc), snap)
    cached_resp = asyncio.run(provider.get_weather_at_station("CNB"))
    assert cached_resp.sourceMetadata.sourceType == SourceType.CACHED
    assert cached_resp.sourceMetadata.freshness == FreshnessLevel.STALE
    assert (cached_resp.sourceMetadata.ageMinutes or 0) >= 199


def test_13_dynamodb_update_preserves_owner_hash_under_stale_read(monkeypatch):
    from app.repositories.storage import DynamoDBRepository

    class FakeTable:
        def __init__(self):
            self.rows = {}
            self.consistent_reads = []

        def put_item(self, Item):
            self.rows[Item["journeyId"]] = dict(Item)

        def update_item(self, Key, UpdateExpression, ExpressionAttributeValues):
            row = self.rows[Key["journeyId"]]
            row["monitoringEnabled"] = ExpressionAttributeValues[":m"]
            row["expiresAt"] = ExpressionAttributeValues[":e"]
            row["payload"] = ExpressionAttributeValues[":p"]

        def get_item(self, Key, ProjectionExpression=None, ConsistentRead=False):
            self.consistent_reads.append(ConsistentRead)
            # Simulate stale eventual read if ConsistentRead is False
            if not ConsistentRead:
                return {}
            item = self.rows.get(Key["journeyId"])
            return {"Item": dict(item)} if item else {}

    fake_journeys = FakeTable()
    repo = DynamoDBRepository.__new__(DynamoDBRepository)
    repo.journeys_tbl = fake_journeys
    repo.assessments_tbl = FakeTable()
    repo.alerts_tbl = FakeTable()

    now = datetime(2026, 12, 20, 1, 0, tzinfo=timezone.utc)
    arr = datetime(2026, 12, 20, 6, 30, tzinfo=IST)
    dep = datetime(2026, 12, 20, 8, 30, tzinfo=IST)
    j = _make_journey(arr, dep, now_utc=now)

    repo.save_journey(j, owner_hash="sess_original_owner_hash")
    j.monitoringEnabled = True
    # Subsequent update without owner_hash must use UpdateItem and preserve ownerHash
    repo.save_journey(j)

    assert repo.get_owner_hash(j.journeyId) == "sess_original_owner_hash"
    loaded = repo.get_journey(j.journeyId)
    assert loaded is not None and loaded.monitoringEnabled is True
    assert all(cr is True for cr in fake_journeys.consistent_reads)
