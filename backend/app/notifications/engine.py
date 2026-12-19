from __future__ import annotations

import hashlib
import os
import uuid
from datetime import datetime, timedelta, timezone

from app.models.schemas import (
    AlertEventType,
    AlertRecord,
    FreshnessLevel,
    JourneyRecord,
    NotificationPreferences,
    RiskAssessment,
    RiskLevel,
)
from app.repositories.storage import StorageRepository

RISK_SEVERITY_ORDER = {
    RiskLevel.UNKNOWN: 0,
    RiskLevel.LOW: 1,
    RiskLevel.MODERATE: 2,
    RiskLevel.HIGH: 3,
    RiskLevel.CRITICAL: 4,
}


def build_dedup_key(
    journey_id: str, event_type: AlertEventType, risk_level: RiskLevel, bucket_ts: datetime
) -> str:
    bucket_str = bucket_ts.strftime("%Y%m%d%H%M")
    raw = f"{journey_id}:{event_type.value}:{risk_level.value}:{bucket_str}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:20]


class NotificationEngine:
    """Manages in-app alerts, deduplication, cooldowns, and optional AWS SNS publishing."""

    def __init__(self, repo: StorageRepository) -> None:
        self.repo = repo
        self.sns_topic_arn = os.getenv("SNS_ALERT_TOPIC_ARN", "").strip()
        self.allow_admin_test_sns = (
            os.getenv("ALLOW_ADMIN_TEST_SNS", "false").lower() == "true"
        )

    def _publish_sns(self, subject: str, message: str) -> str:
        # Public email subscriptions are disabled; SNS is restricted to admin-controlled test topic
        if not self.sns_topic_arn or not self.allow_admin_test_sns:
            return "IN_APP_RECORDED"
        try:
            import boto3

            region = os.getenv("AWS_REGION", "ap-south-1")
            sns = boto3.client("sns", region_name=region)
            sns.publish(TopicArn=self.sns_topic_arn, Subject=subject[:100], Message=message)
            return "SNS_PUBLISHED"
        except Exception:
            return "SNS_FAILED"

    def evaluate_and_notify(
        self,
        journey: JourneyRecord,
        previous: RiskAssessment | None,
        current: RiskAssessment,
        prefs: NotificationPreferences,
        force_monitoring_event: bool = False,
        now_utc: datetime | None = None,
    ) -> AlertRecord | None:
        now = now_utc or datetime.now(timezone.utc)
        prev_risk = previous.riskLevel if previous else None
        curr_risk = current.riskLevel

        event_type: AlertEventType | None = None
        if curr_risk == RiskLevel.CRITICAL and prev_risk != RiskLevel.CRITICAL:
            event_type = AlertEventType.RISK_CRITICAL
        elif (
            prev_risk is not None
            and RISK_SEVERITY_ORDER[curr_risk] > RISK_SEVERITY_ORDER[prev_risk]
        ):
            event_type = AlertEventType.RISK_INCREASED
        elif current.railwaySourceMetadata.freshness == FreshnessLevel.STALE and (
            previous is None
            or previous.railwaySourceMetadata.freshness != FreshnessLevel.STALE
        ):
            event_type = AlertEventType.DATA_STALE
        elif (
            previous is not None
            and previous.nominalBufferMinutes != current.nominalBufferMinutes
        ):
            event_type = AlertEventType.DELAY_UPDATED
        elif force_monitoring_event:
            event_type = AlertEventType.MONITORING_COMPLETED

        if event_type is None:
            return None

        # Cooldown check (skip cooldown for critical escalation)
        existing_alerts = self.repo.list_alerts(journey.journeyId)
        if existing_alerts and event_type != AlertEventType.RISK_CRITICAL:
            latest = existing_alerts[0]
            if (
                latest.eventType == event_type
                and (now - latest.createdAtUtc) < timedelta(minutes=prefs.cooldownMinutes)
            ):
                return None

        dedup_key = build_dedup_key(journey.journeyId, event_type, curr_risk, now)
        if any(a.deduplicationKey == dedup_key for a in existing_alerts):
            return None

        buf_str = (
            f"{current.nominalBufferMinutes} min"
            if current.nominalBufferMinutes is not None
            else "unavailable"
        )
        if event_type == AlertEventType.RISK_CRITICAL:
            msg = (
                f"FogGuard: Your {journey.connectingStation} connection is now CRITICAL risk "
                f"(nominal buffer: {buf_str}). Review alternatives immediately."
            )
        elif event_type == AlertEventType.RISK_INCREASED:
            msg = (
                f"FogGuard: Your {journey.connectingStation} connection risk increased to {curr_risk.value} "
                f"(nominal buffer: {buf_str})."
            )
        elif event_type == AlertEventType.DATA_STALE:
            msg = (
                f"FogGuard: Railway status for train {journey.incomingTrain.trainNumber} at "
                f"{journey.connectingStation} is stale. Confidence reduced to {current.confidenceLevel.value}."
            )
        elif event_type == AlertEventType.DELAY_UPDATED:
            msg = (
                f"FogGuard: Delay updated for {journey.connectingStation} connection — "
                f"risk is {curr_risk.value} (buffer: {buf_str})."
            )
        else:
            msg = (
                f"FogGuard: Monitoring check completed for {journey.connectingStation} — "
                f"{curr_risk.value} risk, {current.confidenceLevel.value} confidence."
            )

        delivery_status = "IN_APP_RECORDED"
        if self.allow_admin_test_sns and self.sns_topic_arn:
            delivery_status = self._publish_sns(
                f"FogGuard Alert: {journey.connectingStation} ({curr_risk.value})",
                msg,
            )

        alert = AlertRecord(
            alertId=f"alrt-{uuid.uuid4().hex[:12]}",
            journeyId=journey.journeyId,
            eventType=event_type,
            previousRisk=prev_risk,
            currentRisk=curr_risk,
            message=msg,
            deliveryStatus=delivery_status,  # type: ignore[arg-type]
            deduplicationKey=dedup_key,
            createdAtUtc=now,
        )
        self.repo.save_alert(alert)
        return alert
