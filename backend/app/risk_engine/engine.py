from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.models.schemas import (
    ConfidenceLevel,
    FogAssessment,
    FreshnessLevel,
    JourneyRecord,
    RiskAssessment,
    RiskFactor,
    RiskLevel,
    SourceMetadata,
    SourceType,
    VisibilityCategory,
    WeatherSnapshot,
)
from app.risk_engine.fog import assess_fog

IST_TZ = ZoneInfo("Asia/Kolkata")
ALGORITHM_VERSION = "1.0.0"

# Configurable freshness thresholds (minutes)
RAILWAY_RECENT_MAX_MIN = 10.0
RAILWAY_AGING_MAX_MIN = 30.0


def ensure_utc(dt: datetime) -> datetime:
    """Ensure datetime is timezone-aware and normalized to UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=IST_TZ).astimezone(timezone.utc)
    return dt.astimezone(timezone.utc)


def format_ist(dt: datetime) -> str:
    return ensure_utc(dt).astimezone(IST_TZ).strftime("%d %b %Y, %H:%M IST")


def classify_railway_freshness(
    delay_updated_at: datetime | None, now_utc: datetime
) -> tuple[FreshnessLevel, float | None]:
    if delay_updated_at is None:
        return FreshnessLevel.UNKNOWN, None
    updated_utc = ensure_utc(delay_updated_at)
    age_minutes = max(0.0, (now_utc - updated_utc).total_seconds() / 60.0)
    if age_minutes <= RAILWAY_RECENT_MAX_MIN:
        return FreshnessLevel.RECENT, round(age_minutes, 1)
    if age_minutes <= RAILWAY_AGING_MAX_MIN:
        return FreshnessLevel.AGING, round(age_minutes, 1)
    return FreshnessLevel.STALE, round(age_minutes, 1)


def compute_arrival_uncertainty(
    freshness: FreshnessLevel,
    age_minutes: float | None,
    fog_assessment: FogAssessment,
) -> tuple[int, int]:
    """Return heuristic (early_margin_minutes, late_margin_minutes) around effective arrival."""
    if freshness == FreshnessLevel.RECENT:
        late_margin = 10
        early_margin = 5
    elif freshness == FreshnessLevel.AGING:
        late_margin = 20
        early_margin = 5
    elif freshness == FreshnessLevel.STALE:
        extra = min(30, int(((age_minutes or 35) - 30) * 0.5))
        late_margin = 30 + extra
        early_margin = 5
    else:  # UNKNOWN
        late_margin = 40
        early_margin = 5

    if fog_assessment.visibilityCategory == VisibilityCategory.VERY_POOR:
        late_margin += 15
    elif fog_assessment.visibilityCategory == VisibilityCategory.POOR:
        late_margin += 10
    elif fog_assessment.visibilityCategory == VisibilityCategory.REDUCED:
        late_margin += 5

    return early_margin, late_margin


def assess_connection_risk(
    journey: JourneyRecord,
    weather: WeatherSnapshot | None = None,
    now_utc: datetime | None = None,
) -> RiskAssessment:
    """Deterministic, explainable connection risk & confidence engine."""
    now = now_utc or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)

    sched_arr_utc = ensure_utc(journey.incomingTrain.scheduledTime)
    onward_dep_utc = ensure_utc(journey.onwardTrain.scheduledTime)

    # Only credit onward delay as extra connection time if onward status is recent (<= 30m) and not future-dated
    raw_onward_delay = journey.onwardTrain.reportedDelayMinutes or 0
    onward_freshness, _ = classify_railway_freshness(
        journey.onwardTrain.delayUpdatedAt, now
    )
    onward_future = (
        journey.onwardTrain.delayUpdatedAt is not None
        and ensure_utc(journey.onwardTrain.delayUpdatedAt) > now + timedelta(minutes=2)
    )
    onward_delay = (
        raw_onward_delay
        if raw_onward_delay > 0
        and onward_freshness in (FreshnessLevel.RECENT, FreshnessLevel.AGING)
        and not onward_future
        else 0
    )
    effective_onward_dep_utc = onward_dep_utc + timedelta(minutes=onward_delay)

    total_required_transfer = (
        journey.requiredTransferMinutes
        + journey.mobilityExtraMinutes
        + journey.platformUncertaintyMinutes
    )

    fog_assessment = assess_fog(weather, now)
    freshness, age_minutes = classify_railway_freshness(
        journey.incomingTrain.delayUpdatedAt, now
    )

    source_type = SourceType.DEMO if journey.sourceMode == "DEMO" else SourceType.MANUAL
    source_name = (
        "FogGuard Synthetic Demo Dataset"
        if journey.sourceMode == "DEMO"
        else "Passenger Manual Entry"
    )
    quality_notes: list[str] = []
    if journey.sourceMode == "DEMO":
        quality_notes.append("Synthetic demonstration data — not live Indian Railways telemetry.")
    if (
        journey.incomingTrain.delayUpdatedAt is not None
        and ensure_utc(journey.incomingTrain.delayUpdatedAt) > now + timedelta(minutes=2)
    ):
        quality_notes.append("Incoming railway update timestamp is in the future; treat status with caution.")
        freshness = FreshnessLevel.UNKNOWN
    elif freshness == FreshnessLevel.STALE:
        quality_notes.append(f"Railway update is {age_minutes:.0f} minutes old (stale).")
    elif freshness == FreshnessLevel.UNKNOWN:
        quality_notes.append("Railway update timestamp is unavailable.")
    if raw_onward_delay > 0 and onward_delay == 0:
        quality_notes.append("Onward train delay update is stale or missing timestamp; not credited as extra buffer.")
    if onward_dep_utc < now - timedelta(hours=2):
        quality_notes.append("Journey departure time is in the past; historical/expired travel window.")
    if fog_assessment.visibilityCategory == VisibilityCategory.UNAVAILABLE:
        quality_notes.append("Weather visibility unavailable; fog impact not included.")

    railway_meta = SourceMetadata(
        source=source_name,
        sourceType=source_type,
        observedAt=journey.incomingTrain.delayUpdatedAt,
        retrievedAt=now,
        isSimulated=(journey.sourceMode == "DEMO"),
        freshness=freshness,
        ageMinutes=age_minutes,
        qualityNotes=quality_notes,
    )

    # Handle missing incoming delay -> UNKNOWN risk & INSUFFICIENT_DATA confidence (no invented buffers)
    if journey.incomingTrain.reportedDelayMinutes is None:
        return RiskAssessment(
            assessmentId=f"asmt-{uuid.uuid4().hex[:12]}",
            journeyId=journey.journeyId,
            riskLevel=RiskLevel.UNKNOWN,
            confidenceLevel=ConfidenceLevel.INSUFFICIENT_DATA,
            heuristicRiskIndex=None,
            scheduledArrivalUtc=sched_arr_utc,
            effectiveArrivalUtc=None,
            earliestPlausibleArrivalUtc=None,
            latestPlausibleArrivalUtc=None,
            onwardDepartureUtc=onward_dep_utc,
            effectiveOnwardDepartureUtc=effective_onward_dep_utc,
            requiredTransferMinutes=total_required_transfer,
            nominalBufferMinutes=None,
            conservativeBufferMinutes=None,
            explanation=(
                "Incoming train delay information is missing, so connection risk and transfer buffers "
                "cannot be reliably calculated. Check official NTES or RailOne status."
            ),
            topFactors=[
                RiskFactor(
                    code="MISSING_DELAY",
                    label="Missing incoming delay",
                    impact="CRITICAL",
                    detail="No reported delay was provided for the incoming train.",
                )
            ],
            dataQualityWarnings=["Incoming train delay is missing; risk is UNKNOWN."] + quality_notes,
            recommendedActions=[
                "Check live train running status on official NTES (enquiry.indianrail.gov.in).",
                "Enter the latest reported delay manually to compute your transfer buffer.",
            ],
            railwaySourceMetadata=railway_meta,
            fogAssessment=fog_assessment,
            weatherSnapshot=weather,
            calculatedAtUtc=now,
            algorithmVersion=ALGORITHM_VERSION,
        )

    incoming_delay = journey.incomingTrain.reportedDelayMinutes
    effective_arr_utc = sched_arr_utc + timedelta(minutes=incoming_delay)

    early_margin, late_margin = compute_arrival_uncertainty(
        freshness, age_minutes, fog_assessment
    )
    earliest_arr_utc = max(sched_arr_utc, effective_arr_utc - timedelta(minutes=early_margin))
    latest_arr_utc = effective_arr_utc + timedelta(minutes=late_margin)

    nominal_buffer = int(
        round((effective_onward_dep_utc - effective_arr_utc).total_seconds() / 60.0)
        - total_required_transfer
    )
    conservative_buffer = int(
        round((effective_onward_dep_utc - latest_arr_utc).total_seconds() / 60.0)
        - total_required_transfer
    )

    # Risk classification (nominal + conservative buffer + weather context)
    if nominal_buffer < 0:
        risk_level = RiskLevel.CRITICAL
        heuristic_index = min(100, 82 + min(18, abs(nominal_buffer)))
    elif nominal_buffer < 15 or conservative_buffer < 0:
        risk_level = RiskLevel.HIGH
        heuristic_index = 68 if conservative_buffer < 0 else 62
        if fog_assessment.fogRiskContribution in ("HIGH", "MODERATE"):
            heuristic_index = min(85, heuristic_index + 8)
    elif nominal_buffer < 35 or conservative_buffer < 15:
        risk_level = RiskLevel.MODERATE
        heuristic_index = 42
        if fog_assessment.fogRiskContribution in ("HIGH", "MODERATE"):
            heuristic_index = min(58, heuristic_index + 8)
    else:
        risk_level = RiskLevel.LOW
        heuristic_index = 15
        if fog_assessment.fogRiskContribution == "HIGH":
            heuristic_index = 28

    # Separate Confidence classification
    if freshness == FreshnessLevel.UNKNOWN:
        confidence_level = ConfidenceLevel.LOW
    elif freshness == FreshnessLevel.STALE:
        confidence_level = ConfidenceLevel.LOW
    elif freshness == FreshnessLevel.AGING or fog_assessment.visibilityCategory == VisibilityCategory.UNAVAILABLE:
        confidence_level = ConfidenceLevel.MEDIUM
    else:
        confidence_level = ConfidenceLevel.HIGH

    # Build explainable factors
    factors: list[RiskFactor] = [
        RiskFactor(
            code="INCOMING_DELAY",
            label="Incoming train delay",
            impact="CRITICAL" if incoming_delay >= 60 else ("WARNING" if incoming_delay >= 20 else "POSITIVE"),
            detail=f"Incoming train {journey.incomingTrain.trainNumber} is reported {incoming_delay} min late.",
        ),
        RiskFactor(
            code="TRANSFER_BUFFER",
            label="Nominal & conservative transfer buffer",
            impact="CRITICAL" if nominal_buffer < 0 else ("WARNING" if nominal_buffer < 20 else "POSITIVE"),
            detail=(
                f"After {total_required_transfer} min transfer requirement, nominal buffer is "
                f"{nominal_buffer} min (conservative: {conservative_buffer} min)."
            ),
        ),
        RiskFactor(
            code="DATA_FRESHNESS",
            label="Railway update freshness",
            impact="WARNING" if freshness in (FreshnessLevel.STALE, FreshnessLevel.UNKNOWN) else "NEUTRAL",
            detail=(
                f"Railway status is {freshness.value.lower()}"
                + (f" ({age_minutes:.0f} min old)." if age_minutes is not None else " (no timestamp).")
            ),
        ),
        RiskFactor(
            code="FOG_VISIBILITY",
            label="Station weather & visibility",
            impact=(
                "CRITICAL"
                if fog_assessment.fogRiskContribution == "HIGH"
                else ("WARNING" if fog_assessment.fogRiskContribution == "MODERATE" else "NEUTRAL")
            ),
            detail=fog_assessment.summary,
        ),
    ]

    if onward_delay > 0:
        factors.append(
            RiskFactor(
                code="ONWARD_DELAY",
                label="Onward train delay",
                impact="POSITIVE",
                detail=f"Onward train {journey.onwardTrain.trainNumber} is also delayed by {onward_delay} min, increasing buffer.",
            )
        )

    warnings: list[str] = list(quality_notes)
    if onward_dep_utc < sched_arr_utc:
        warnings.append(
            "Contradictory schedule: onward departure is earlier than scheduled incoming arrival. Verify travel dates."
        )
        factors.append(
            RiskFactor(
                code="CONTRADICTORY_SCHEDULE",
                label="Contradictory schedule timestamps",
                impact="CRITICAL",
                detail="Onward departure time is earlier than incoming scheduled arrival.",
            )
        )
    if conservative_buffer < 0 <= nominal_buffer:
        warnings.append(
            "Nominal buffer is positive, but arrival uncertainty pushes the conservative buffer negative."
        )

    actions: list[str] = []
    if risk_level in (RiskLevel.CRITICAL, RiskLevel.HIGH):
        actions.append("Review schedule-based alternative trains from the connecting station immediately.")
        actions.append("Verify live running status on official NTES before leaving for the station.")
    elif risk_level == RiskLevel.MODERATE:
        actions.append("Enable monitoring to get alerted if incoming delay worsens.")
        actions.append("Keep platform transfer route ready and avoid unnecessary delays at the station.")
    else:
        actions.append("Connection currently has a healthy buffer; keep monitoring enabled for winter fog changes.")

    if freshness in (FreshnessLevel.STALE, FreshnessLevel.UNKNOWN):
        actions.append("Refresh railway status manually — the current update may be outdated.")

    age_phrase = (
        f"The railway update is {age_minutes:.0f} minutes old"
        if age_minutes is not None
        else "The railway update age is unknown"
    )
    explanation = (
        f"Your incoming train is reported {incoming_delay} minutes late "
        f"(estimated arrival {format_ist(effective_arr_utc)}). "
        f"After allowing {total_required_transfer} minutes for the station transfer, "
        f"your remaining nominal buffer is {nominal_buffer} minutes "
        f"(conservative buffer: {conservative_buffer} minutes). "
        f"{age_phrase}, so the connection is classified as {risk_level.value} risk "
        f"with {confidence_level.value} confidence."
    )

    return RiskAssessment(
        assessmentId=f"asmt-{uuid.uuid4().hex[:12]}",
        journeyId=journey.journeyId,
        riskLevel=risk_level,
        confidenceLevel=confidence_level,
        heuristicRiskIndex=heuristic_index,
        scheduledArrivalUtc=sched_arr_utc,
        effectiveArrivalUtc=effective_arr_utc,
        earliestPlausibleArrivalUtc=earliest_arr_utc,
        latestPlausibleArrivalUtc=latest_arr_utc,
        onwardDepartureUtc=onward_dep_utc,
        effectiveOnwardDepartureUtc=effective_onward_dep_utc,
        requiredTransferMinutes=total_required_transfer,
        nominalBufferMinutes=nominal_buffer,
        conservativeBufferMinutes=conservative_buffer,
        explanation=explanation,
        topFactors=factors,
        dataQualityWarnings=warnings,
        recommendedActions=actions,
        railwaySourceMetadata=railway_meta,
        fogAssessment=fog_assessment,
        weatherSnapshot=weather,
        calculatedAtUtc=now,
        algorithmVersion=ALGORITHM_VERSION,
    )
