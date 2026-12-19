from __future__ import annotations

import os
import time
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
    def save_journey(self, journey: JourneyRecord, owner_hash: str | None = None) -> None: ...

    @abstractmethod
    def get_journey(self, journey_id: str) -> JourneyRecord | None: ...

    @abstractmethod
    def get_owner_hash(self, journey_id: str) -> str | None: ...

    @abstractmethod
    def list_monitored_journeys(
        self,
        owner_hash: str | None = None,
        limit: int = 25,
        now_epoch: int | None = None,
    ) -> list[JourneyRecord]: ...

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
        self.owners: dict[str, str] = {}
        self.assessments: dict[str, list[RiskAssessment]] = {}
        self.alerts: dict[str, list[AlertRecord]] = {}
        self.preferences: dict[str, NotificationPreferences] = {}

    def save_journey(self, journey: JourneyRecord, owner_hash: str | None = None) -> None:
        self.journeys[journey.journeyId] = journey
        if owner_hash is not None:
            self.owners[journey.journeyId] = owner_hash

    def get_journey(self, journey_id: str) -> JourneyRecord | None:
        return self.journeys.get(journey_id)

    def get_owner_hash(self, journey_id: str) -> str | None:
        return self.owners.get(journey_id)

    def list_monitored_journeys(
        self,
        owner_hash: str | None = None,
        limit: int = 25,
        now_epoch: int | None = None,
    ) -> list[JourneyRecord]:
        now_ts = now_epoch if now_epoch is not None else int(time.time())
        results: list[JourneyRecord] = []
        for j in self.journeys.values():
            if not j.monitoringEnabled or j.expiresAtEpoch <= now_ts:
                continue
            if owner_hash is not None and self.owners.get(j.journeyId) != owner_hash:
                continue
            results.append(j)
            if len(results) >= limit:
                break
        return results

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

    def save_journey(self, journey: JourneyRecord, owner_hash: str | None = None) -> None:
        if owner_hash is not None:
            self.journeys_tbl.put_item(
                Item={
                    "journeyId": journey.journeyId,
                    "monitoringEnabled": "true" if journey.monitoringEnabled else "false",
                    "expiresAt": journey.expiresAtEpoch,
                    "ownerHash": owner_hash,
                    "payload": journey.model_dump_json(),
                }
            )
            return

        # Atomic UpdateItem preserves existing ownerHash without relying on a prior read
        self.journeys_tbl.update_item(
            Key={"journeyId": journey.journeyId},
            UpdateExpression="SET monitoringEnabled = :m, expiresAt = :e, payload = :p",
            ExpressionAttributeValues={
                ":m": "true" if journey.monitoringEnabled else "false",
                ":e": journey.expiresAtEpoch,
                ":p": journey.model_dump_json(),
            },
        )

    def get_journey(self, journey_id: str) -> JourneyRecord | None:
        resp = self.journeys_tbl.get_item(
            Key={"journeyId": journey_id},
            ConsistentRead=True,
        )
        item = resp.get("Item")
        if not item:
            return None
        return JourneyRecord.model_validate_json(item["payload"])

    def get_owner_hash(self, journey_id: str) -> str | None:
        resp = self.journeys_tbl.get_item(
            Key={"journeyId": journey_id},
            ProjectionExpression="ownerHash",
            ConsistentRead=True,
        )
        item = resp.get("Item")
        return item.get("ownerHash") if item else None

    def list_monitored_journeys(
        self,
        owner_hash: str | None = None,
        limit: int = 25,
        now_epoch: int | None = None,
    ) -> list[JourneyRecord]:
        from boto3.dynamodb.conditions import Attr, Key

        now_ts = now_epoch if now_epoch is not None else int(time.time())
        filter_expr = Attr("expiresAt").gt(now_ts)
        if owner_hash is not None:
            filter_expr = filter_expr & Attr("ownerHash").eq(owner_hash)

        results: list[JourneyRecord] = []
        last_key = None
        while len(results) < limit:
            kwargs: dict[str, Any] = {
                "IndexName": "monitoring-index",
                "KeyConditionExpression": Key("monitoringEnabled").eq("true"),
                "FilterExpression": filter_expr,
                "Limit": limit,
            }
            if last_key:
                kwargs["ExclusiveStartKey"] = last_key
            resp = self.journeys_tbl.query(**kwargs)
            for it in resp.get("Items", []):
                results.append(JourneyRecord.model_validate_json(it["payload"]))
                if len(results) >= limit:
                    break
            last_key = resp.get("LastEvaluatedKey")
            if not last_key:
                break
        return results

    def save_assessment(self, assessment: RiskAssessment) -> None:
        self.assessments_tbl.put_item(
            Item={
                "journeyId": assessment.journeyId,
                "createdAt": assessment.calculatedAtUtc.isoformat(),
                "assessmentId": assessment.assessmentId,
                "expiresAt": int(time.time()) + 7 * 86400,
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
                "expiresAt": int(time.time()) + 7 * 86400,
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
