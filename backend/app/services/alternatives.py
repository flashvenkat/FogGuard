from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.models.schemas import (
    AlternativeJourney,
    FreshnessLevel,
    JourneyRecord,
    RiskAssessment,
    SourceMetadata,
    SourceType,
)
from app.providers.railway import RailwayProvider
from app.risk_engine.engine import ensure_utc


def find_alternative_journeys(
    journey: JourneyRecord,
    assessment: RiskAssessment,
    railway_provider: RailwayProvider,
    now_utc: datetime | None = None,
) -> list[AlternativeJourney]:
    """Find and deterministically rank schedule-based alternative trains (DEMO mode only)."""
    if journey.sourceMode != "DEMO" or assessment.latestPlausibleArrivalUtc is None:
        return []

    now = now_utc or datetime.now(timezone.utc)
    sched_arr_utc = ensure_utc(journey.incomingTrain.scheduledTime)
    catalog = railway_provider.get_alternative_catalog()

    candidates: list[AlternativeJourney] = []
    for item in catalog:
        if (
            item["fromStation"].upper() != journey.connectingStation.upper()
            or item["toStation"].upper() != journey.destination.upper()
        ):
            continue
        dep_utc = sched_arr_utc + timedelta(
            minutes=item["departureOffsetMinutesFromScheduledArrival"]
        )
        arr_utc = dep_utc + timedelta(minutes=item["durationMinutes"])

        # Assess feasibility using conservative arrival range (latestPlausibleArrivalUtc)
        buffer_min = int(
            round((dep_utc - assessment.latestPlausibleArrivalUtc).total_seconds() / 60.0)
            - assessment.requiredTransferMinutes
        )
        if buffer_min < 10:
            continue

        reason = (
            f"Departs {journey.connectingStation} with a {buffer_min}-minute transfer buffer "
            f"after your estimated arrival."
        )
        candidates.append(
            AlternativeJourney(
                trainNumber=item["trainNumber"],
                trainName=item["trainName"],
                fromStation=item["fromStation"],
                toStation=item["toStation"],
                departureUtc=dep_utc,
                arrivalUtc=arr_utc,
                durationMinutes=item["durationMinutes"],
                transferBufferMinutes=buffer_min,
                direct=item.get("direct", True),
                availabilityLabel="Schedule-based alternative — availability not verified",
                officialEnquiryUrl="https://www.irctc.co.in/nget/train-search",
                sourceMetadata=SourceMetadata(
                    source="FogGuard Synthetic Schedule Catalog",
                    sourceType=SourceType.DEMO,
                    observedAt=now,
                    retrievedAt=now,
                    isSimulated=True,
                    freshness=FreshnessLevel.RECENT,
                    ageMinutes=0.0,
                    qualityNotes=["Synthetic schedule entry; verify seat availability on IRCTC/NTES."],
                ),
                recommendationReason=reason,
            )
        )

    # Deterministic ranking: earliest arrival first, then larger buffer, then trainNumber
    candidates.sort(key=lambda c: (c.arrivalUtc, -c.transferBufferMinutes, c.trainNumber))
    return candidates
