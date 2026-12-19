from __future__ import annotations

import json
import os
from abc import ABC, abstractmethod
from typing import Any

from app.models.schemas import (
    AlertRecord,
    JourneyRecord,
    NotificationPreferences,
    RiskAssessment,
)


class StorageRepository(ABC):
    @abstractmethod
    def save_journey(self, journey: JourneyRecord) -> None: ...

    @abstractmethod
    def get_journey(self, journey_id: str) -> JourneyRecord | None: ...

    @abstractmethod
    def list_monitored_journeys(self) -> list[JourneyRecord]: ...

    @abstractmethod
    def save_assessment(self, assessment: RiskAssessment) -> None: ...

    @abstractmethod
    def get_latest_assessment(self, journey_id: str) -> RiskAssessment | None: ...

    @abstractmethod
    def save_alert(self, alert: AlertRecord) -> None: ...

    @abstractmethod
    def list_alerts(self, journey_id: str) -> list[AlertRecord]: ...

    @abstractmethod
    def save_preferences(self, prefs: NotificationPreferences) -> None: ...

    @abstractmethod
    def get_preferences(self, journey_id: str) -> NotificationPreferences: ...


class MemoryRepository(StorageRepository):
    """In-memory repository for local development and fast unit testing."""

    def __init__(self) -> None:
        self.journeys: dict[str, JourneyRecord] = {}
        self.assessments: dict[str, list[RiskAssessment]] = {}
        self.alerts: dict[str, list[AlertRecord]] = {}
        self.preferences: dict[str, NotificationPreferences] = {}

    def save_journey(self, journey: JourneyRecord) -> None:
        self.journeys[journey.journeyId] = journey

    def get_journey(self, journey_id: str) -> JourneyRecord | None:
        return self.journeys.get(journey_id)

    def list_monitored_journeys(self) -> list[JourneyRecord]:
        return [j for j in self.journeys.values() if j.monitoringEnabled]

    def save_assessment(self, assessment: RiskAssessment) -> None:
        self.assessments.setdefault(assessment.journeyId, []).append(assessment)

    def get_latest_assessment(self, journey_id: str) -> RiskAssessment | None:
        items = self.assessments.get(journey_id, [])
        return items[-1] if items else None

    def save_alert(self, alert: AlertRecord) -> None:
        existing = self.alerts.setdefault(alert.journeyId, [])
        if any(a.deduplicationKey == alert.deduplicationKey for a in existing):
            return
        existing.append(alert)

    def list_alerts(self, journey_id: str) -> list[AlertRecord]:
        return list(reversed(self.alerts.get(journey_id, [])))

    def save_preferences(self, prefs: NotificationPreferences) -> None:
        self.preferences[prefs.journeyId] = prefs

    def get_preferences(self, journey_id: str) -> NotificationPreferences:
        return self.preferences.get(
            journey_id, NotificationPreferences(journeyId=journey_id)
        )


class DynamoDBRepository(StorageRepository):
    """AWS DynamoDB repository used when STORAGE_BACKEND=dynamodb in Lambda."""

    def __init__(self) -> None:
        import boto3

        region = os.getenv("AWS_REGION", "ap-south-1")
        ddb = boto3.resource("dynamodb", region_name=region)
        self.journeys_tbl = ddb.Table(os.getenv("DYNAMODB_TABLE_JOURNEYS", "FogGuard-Journeys"))
        self.assessments_tbl = ddb.Table(
            os.getenv("DYNAMODB_TABLE_ASSESSMENTS", "FogGuard-Assessments")
        )
        self.alerts_tbl = ddb.Table(os.getenv("DYNAMODB_TABLE_ALERTS", "FogGuard-Alerts"))

    def save_journey(self, journey: JourneyRecord) -> None:
        item: dict[str, Any] = {
            "journeyId": journey.journeyId,
            "ownerId": journey.ownerId,
            "monitoringEnabled": "true" if journey.monitoringEnabled else "false",
            "expiresAt": journey.expiresAtEpoch,
            "payload": journey.model_dump_json(),
        }
        self.journeys_tbl.put_item(Item=item)

    def get_journey(self, journey_id: str) -> JourneyRecord | None:
        resp = self.journeys_tbl.get_item(Key={"journeyId": journey_id})
        item = resp.get("Item")
        if not item:
            return None
        return JourneyRecord.model_validate_json(item["payload"])

    def list_monitored_journeys(self) -> list[JourneyRecord]:
        from boto3.dynamodb.conditions import Key

        resp = self.journeys_tbl.query(
            IndexName="monitoring-index",
            KeyConditionExpression=Key("monitoringEnabled").eq("true"),
        )
        return [
            JourneyRecord.model_validate_json(it["payload"])
            for it in resp.get("Items", [])
        ]

    def save_assessment(self, assessment: RiskAssessment) -> None:
        self.assessments_tbl.put_item(
            Item={
                "journeyId": assessment.journeyId,
                "createdAt": assessment.calculatedAtUtc.isoformat(),
                "assessmentId": assessment.assessmentId,
                "payload": assessment.model_dump_json(),
            }
        )

    def get_latest_assessment(self, journey_id: str) -> RiskAssessment | None:
        from boto3.dynamodb.conditions import Key

        resp = self.assessments_tbl.query(
            KeyConditionExpression=Key("journeyId").eq(journey_id),
            ScanIndexForward=False,
            Limit=1,
        )
        items = resp.get("Items", [])
        if not items:
            return None
        return RiskAssessment.model_validate_json(items[0]["payload"])

    def save_alert(self, alert: AlertRecord) -> None:
        self.alerts_tbl.put_item(
            Item={
                "journeyId": alert.journeyId,
                "createdAt": alert.createdAtUtc.isoformat(),
                "alertId": alert.alertId,
                "deduplicationKey": alert.deduplicationKey,
                "payload": alert.model_dump_json(),
            }
        )

    def list_alerts(self, journey_id: str) -> list[AlertRecord]:
        from boto3.dynamodb.conditions import Key

        resp = self.alerts_tbl.query(
            KeyConditionExpression=Key("journeyId").eq(journey_id),
            ScanIndexForward=False,
            Limit=50,
        )
        return [
            AlertRecord.model_validate_json(it["payload"])
            for it in resp.get("Items", [])
        ]

    def save_preferences(self, prefs: NotificationPreferences) -> None:
        import time

        self.journeys_tbl.put_item(
            Item={
                "journeyId": f"PREFS#{prefs.journeyId}",
                "monitoringEnabled": "false",
                "expiresAt": int(time.time()) + 3 * 86400,
                "payload": prefs.model_dump_json(),
            }
        )

    def get_preferences(self, journey_id: str) -> NotificationPreferences:
        resp = self.journeys_tbl.get_item(Key={"journeyId": f"PREFS#{journey_id}"})
        item = resp.get("Item")
        if not item:
            return NotificationPreferences(journeyId=journey_id)
        return NotificationPreferences.model_validate_json(item["payload"])


def create_repository() -> StorageRepository:
    backend = os.getenv("STORAGE_BACKEND", "memory").lower()
    if backend == "dynamodb":
        return DynamoDBRepository()
    return MemoryRepository()
