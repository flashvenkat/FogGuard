from __future__ import annotations

import json
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from app.models.schemas import (
    DemoScenarioSummary,
    JourneyCreateRequest,
    StationInfo,
    TrainLegInput,
)

DATA_DIR = Path(__file__).resolve().parents[3] / "data"
STATIONS_PATH = DATA_DIR / "stations" / "stations.json"
SCENARIOS_PATH = DATA_DIR / "demo" / "scenarios.json"


def load_stations() -> list[StationInfo]:
    with STATIONS_PATH.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    return [StationInfo(**item) for item in raw]


def get_station_by_code(code: str) -> StationInfo | None:
    target = code.strip().upper()
    for s in load_stations():
        if s.code == target:
            return s
    return None


def load_demo_payload() -> dict[str, Any]:
    with SCENARIOS_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


class RailwayProvider(ABC):
    @abstractmethod
    def get_station_details(self, station_code: str) -> StationInfo | None:
        raise NotImplementedError

    @abstractmethod
    def get_alternative_catalog(self) -> list[dict[str, Any]]:
        raise NotImplementedError


class DemoRailwayProvider(RailwayProvider):
    """Deterministic synthetic railway provider for hackathon demonstration scenarios."""

    def get_station_details(self, station_code: str) -> StationInfo | None:
        return get_station_by_code(station_code)

    def get_alternative_catalog(self) -> list[dict[str, Any]]:
        return load_demo_payload().get("alternativeCatalog", [])

    def list_scenarios(self) -> list[DemoScenarioSummary]:
        scenarios = load_demo_payload().get("scenarios", [])
        summaries: list[DemoScenarioSummary] = []
        for s in scenarios:
            steps = s.get("advanceSteps", [])
            summaries.append(
                DemoScenarioSummary(
                    scenarioId=s["scenarioId"],
                    label=s["label"],
                    description=s["description"],
                    origin=s["origin"],
                    connectingStation=s["connectingStation"],
                    destination=s["destination"],
                    travelDate=s["travelDate"],
                    weatherMode=s["weatherMode"],
                    isSimulated=True,
                    canAdvance=len(steps) > 0,
                    advanceStepCount=len(steps),
                )
            )
        return summaries

    def get_scenario_raw(self, scenario_id: str) -> dict[str, Any] | None:
        for s in load_demo_payload().get("scenarios", []):
            if s["scenarioId"] == scenario_id:
                return s
        return None

    def build_journey_request_from_scenario(
        self, scenario_id: str, now_utc: datetime | None = None
    ) -> JourneyCreateRequest | None:
        raw = self.get_scenario_raw(scenario_id)
        if not raw:
            return None
        now = now_utc or datetime.now(timezone.utc)
        inc = raw["incomingTrain"]
        onw = raw["onwardTrain"]
        updated_at = now - timedelta(minutes=inc.get("delayUpdatedMinutesAgo", 5))
        return JourneyCreateRequest(
            origin=raw["origin"],
            destination=raw["destination"],
            connectingStation=raw["connectingStation"],
            travelDate=raw["travelDate"],
            requiredTransferMinutes=raw["requiredTransferMinutes"],
            mobilityExtraMinutes=raw.get("mobilityExtraMinutes", 0),
            platformUncertaintyMinutes=0,
            sourceMode="DEMO",
            scenarioId=scenario_id,
            incomingTrain=TrainLegInput(
                trainNumber=inc["trainNumber"],
                trainName=inc["trainName"],
                scheduledTime=datetime.fromisoformat(inc["scheduledArrival"]),
                reportedDelayMinutes=inc["reportedDelayMinutes"],
                delayUpdatedAt=updated_at,
            ),
            onwardTrain=TrainLegInput(
                trainNumber=onw["trainNumber"],
                trainName=onw["trainName"],
                scheduledTime=datetime.fromisoformat(onw["scheduledDeparture"]),
                reportedDelayMinutes=onw.get("reportedDelayMinutes", 0),
                delayUpdatedAt=now,
            ),
        )


class ManualRailwayProvider(RailwayProvider):
    """Passenger-entered railway schedule and delay provider."""

    def get_station_details(self, station_code: str) -> StationInfo | None:
        return get_station_by_code(station_code)

    def get_alternative_catalog(self) -> list[dict[str, Any]]:
        return load_demo_payload().get("alternativeCatalog", [])
