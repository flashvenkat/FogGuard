from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from app.models.schemas import (
    AlertRecord,
    JourneyCreateRequest,
    JourneyDetailResponse,
    JourneyRecord,
    JourneyUpdateRequest,
    MonitoringToggleRequest,
    NotificationPreferences,
)
from app.notifications.engine import NotificationEngine
from app.providers.railway import DemoRailwayProvider, ManualRailwayProvider
from app.providers.weather import WeatherProvider
from app.repositories.storage import StorageRepository
from app.risk_engine.engine import assess_connection_risk
from app.services.alternatives import find_alternative_journeys


class JourneyService:
    def __init__(
        self,
        repo: StorageRepository,
        weather_provider: WeatherProvider,
        notification_engine: NotificationEngine,
    ) -> None:
        self.repo = repo
        self.weather_provider = weather_provider
        self.notifications = notification_engine
        self.demo_provider = DemoRailwayProvider()
        self.manual_provider = ManualRailwayProvider()

    async def create_journey(
        self, req: JourneyCreateRequest, owner_hash: str
    ) -> JourneyDetailResponse:
        now = datetime.now(timezone.utc)
        journey_id = f"jrn-{uuid.uuid4().hex[:12]}"
        expires_epoch = int((now + timedelta(days=3)).timestamp())

        journey = JourneyRecord(
            journeyId=journey_id,
            origin=req.origin.upper(),
            destination=req.destination.upper(),
            connectingStation=req.connectingStation.upper(),
            travelDate=req.travelDate,
            incomingTrain=req.incomingTrain,
            onwardTrain=req.onwardTrain,
            requiredTransferMinutes=req.requiredTransferMinutes,
            mobilityExtraMinutes=req.mobilityExtraMinutes,
            platformUncertaintyMinutes=req.platformUncertaintyMinutes,
            sourceMode=req.sourceMode,
            scenarioId=req.scenarioId,
            demoStepIndex=0,
            monitoringEnabled=False,
            createdAtUtc=now,
            updatedAtUtc=now,
            expiresAtEpoch=expires_epoch,
        )
        self.repo.save_journey(journey, owner_hash=owner_hash)
        return await self.assess_and_assemble(journey)

    async def assess_and_assemble(
        self,
        journey: JourneyRecord,
        force_monitoring_event: bool = False,
    ) -> JourneyDetailResponse:
        now = datetime.now(timezone.utc)
        prev_assessment = self.repo.get_latest_assessment(journey.journeyId)
        weather = await self.weather_provider.get_weather_at_station(
            journey.connectingStation, scenario_id=journey.scenarioId
        )
        assessment = assess_connection_risk(journey, weather=weather, now_utc=now)
        self.repo.save_assessment(assessment)

        journey.latestAssessment = assessment
        journey.updatedAtUtc = now
        self.repo.save_journey(journey)

        prefs = self.repo.get_preferences(journey.journeyId)
        if journey.monitoringEnabled or force_monitoring_event:
            self.notifications.evaluate_and_notify(
                journey,
                prev_assessment,
                assessment,
                prefs,
                force_monitoring_event=force_monitoring_event,
                now_utc=now,
            )

        provider = (
            self.demo_provider if journey.sourceMode == "DEMO" else self.manual_provider
        )
        alternatives = find_alternative_journeys(journey, assessment, provider, now_utc=now)
        alerts = self.repo.list_alerts(journey.journeyId)
        return JourneyDetailResponse(
            journey=journey,
            assessment=assessment,
            alternatives=alternatives,
            alerts=alerts,
            preferences=prefs,
        )

    async def update_journey(
        self, journey_id: str, patch: JourneyUpdateRequest
    ) -> JourneyDetailResponse | None:
        journey = self.repo.get_journey(journey_id)
        if not journey:
            return None
        now = datetime.now(timezone.utc)

        if patch.incomingDelayMinutes is not None:
            journey.incomingTrain.reportedDelayMinutes = patch.incomingDelayMinutes
            journey.incomingTrain.delayUpdatedAt = patch.incomingDelayUpdatedAt or now
        if patch.onwardDelayMinutes is not None:
            journey.onwardTrain.reportedDelayMinutes = patch.onwardDelayMinutes
            journey.onwardTrain.delayUpdatedAt = now
        if patch.requiredTransferMinutes is not None:
            journey.requiredTransferMinutes = patch.requiredTransferMinutes
        if patch.mobilityExtraMinutes is not None:
            journey.mobilityExtraMinutes = patch.mobilityExtraMinutes
        if patch.platformUncertaintyMinutes is not None:
            journey.platformUncertaintyMinutes = patch.platformUncertaintyMinutes
        if patch.monitoringEnabled is not None:
            journey.monitoringEnabled = patch.monitoringEnabled

        return await self.assess_and_assemble(journey)

    async def toggle_monitoring(
        self, journey_id: str, req: MonitoringToggleRequest
    ) -> JourneyDetailResponse | None:
        journey = self.repo.get_journey(journey_id)
        if not journey:
            return None
        journey.monitoringEnabled = req.enabled
        # Public email subscriptions disabled until per-recipient verification is implemented
        prefs = NotificationPreferences(
            journeyId=journey_id,
            inAppEnabled=True,
            emailEnabled=False,
            emailAddress=None,
            cooldownMinutes=req.cooldownMinutes,
            snsSubscriptionStatus="NOT_CONFIGURED",
        )
        self.repo.save_preferences(prefs)
        return await self.assess_and_assemble(journey, force_monitoring_event=req.enabled)

    async def refresh_monitored_journeys(
        self, owner_hash: str | None = None, limit: int = 25
    ) -> list[AlertRecord]:
        generated: list[AlertRecord] = []
        journeys = self.repo.list_monitored_journeys(owner_hash=owner_hash, limit=limit)
        for journey in journeys:
            prev = self.repo.get_latest_assessment(journey.journeyId)
            res = await self.assess_and_assemble(journey, force_monitoring_event=True)
            if res.alerts:
                latest = res.alerts[0]
                if prev is None or latest.createdAtUtc >= res.assessment.calculatedAtUtc - timedelta(seconds=5):
                    generated.append(latest)
        return generated
