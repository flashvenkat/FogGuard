from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
SESSION_HDR = {"X-Session-Token": "test-session-token-123456"}


def test_health_endpoint():
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert "X-Request-Id" in resp.headers


def test_stations_and_demo_scenarios_list():
    st = client.get("/api/v1/stations")
    assert st.status_code == 200
    assert len(st.json()) >= 10

    sc = client.get("/api/v1/demo/scenarios")
    assert sc.status_code == 200
    scenarios = sc.json()
    assert len(scenarios) == 6
    assert all(item["isSimulated"] is True for item in scenarios)


def test_demo_scenario_start_advance_and_monitoring_flow():
    # Start Scenario B (Tight connection)
    start_resp = client.post(
        "/api/v1/demo/scenarios/scenario-b-tight/start",
        headers=SESSION_HDR,
    )
    assert start_resp.status_code in (200, 201)
    data = start_resp.json()
    journey_id = data["journey"]["journeyId"]
    assert data["assessment"]["riskLevel"] in ("MODERATE", "HIGH")

    # Enable monitoring
    mon_resp = client.post(
        f"/api/v1/journeys/{journey_id}/monitoring",
        headers=SESSION_HDR,
        json={"enabled": True, "emailEnabled": False, "cooldownMinutes": 30},
    )
    assert mon_resp.status_code == 200
    assert mon_resp.json()["journey"]["monitoringEnabled"] is True
    assert len(mon_resp.json()["alerts"]) >= 1

    # Advance scenario to worsen delay -> should escalate risk and record alert
    adv_resp = client.post(
        f"/api/v1/demo/scenarios/scenario-b-tight/advance?journeyId={journey_id}",
        headers=SESSION_HDR,
    )
    assert adv_resp.status_code == 200
    adv_data = adv_resp.json()
    assert adv_data["assessment"]["riskLevel"] in ("HIGH", "CRITICAL")
    assert len(adv_data["alerts"]) >= 1


def test_manual_journey_creation_and_invalid_input_rejected():
    bad = client.post(
        "/api/v1/journeys",
        headers=SESSION_HDR,
        json={
            "origin": "NDLS",
            "destination": "BSB",
            "connectingStation": "CNB",
            "travelDate": "invalid-date",
            "incomingTrain": {
                "trainNumber": "12345",
                "trainName": "Test",
                "scheduledTime": "2026-12-20T06:00:00+05:30",
            },
            "onwardTrain": {
                "trainNumber": "54321",
                "trainName": "Test 2",
                "scheduledTime": "2026-12-20T08:00:00+05:30",
            },
        },
    )
    assert bad.status_code == 422

    good = client.post(
        "/api/v1/journeys",
        headers=SESSION_HDR,
        json={
            "origin": "NDLS",
            "destination": "BSB",
            "connectingStation": "CNB",
            "travelDate": "2026-12-20",
            "requiredTransferMinutes": 20,
            "mobilityExtraMinutes": 10,
            "sourceMode": "MANUAL",
            "incomingTrain": {
                "trainNumber": "12302",
                "trainName": "Manual Test Rajdhani",
                "scheduledTime": "2026-12-20T06:00:00+05:30",
                "reportedDelayMinutes": 25,
                "delayUpdatedAt": "2026-12-20T00:15:00+00:00",
            },
            "onwardTrain": {
                "trainNumber": "12560",
                "trainName": "Manual Test Shiv Ganga",
                "scheduledTime": "2026-12-20T07:30:00+05:30",
                "reportedDelayMinutes": 0,
            },
        },
    )
    assert good.status_code == 201
    assert good.json()["journey"]["sourceMode"] == "MANUAL"
    assert good.json()["alternatives"] == []
