from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Literal
from pydantic import BaseModel, Field, field_validator


class SourceType(str, Enum):
    LIVE = "LIVE"
    CACHED = "CACHED"
    MANUAL = "MANUAL"
    DEMO = "DEMO"
    UNAVAILABLE = "UNAVAILABLE"


class FreshnessLevel(str, Enum):
    RECENT = "RECENT"
    AGING = "AGING"
    STALE = "STALE"
    UNKNOWN = "UNKNOWN"


class VisibilityCategory(str, Enum):
    GOOD = "GOOD"
    REDUCED = "REDUCED"
    POOR = "POOR"
    VERY_POOR = "VERY_POOR"
    UNAVAILABLE = "UNAVAILABLE"


class RiskLevel(str, Enum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"
    UNKNOWN = "UNKNOWN"


class ConfidenceLevel(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"


class AlertEventType(str, Enum):
    RISK_INCREASED = "RISK_INCREASED"
    RISK_CRITICAL = "RISK_CRITICAL"
    DELAY_UPDATED = "DELAY_UPDATED"
    ALTERNATIVE_FOUND = "ALTERNATIVE_FOUND"
    DATA_STALE = "DATA_STALE"
    MONITORING_COMPLETED = "MONITORING_COMPLETED"


class SourceMetadata(BaseModel):
    source: str
    sourceType: SourceType
    observedAt: datetime | None = None
    retrievedAt: datetime
    isSimulated: bool = False
    freshness: FreshnessLevel = FreshnessLevel.UNKNOWN
    ageMinutes: float | None = None
    qualityNotes: list[str] = Field(default_factory=list)


class StationInfo(BaseModel):
    code: str
    name: str
    city: str
    state: str
    lat: float
    lon: float
    defaultTransferMinutes: int
    fogProne: bool = False


class TrainLegInput(BaseModel):
    trainNumber: str = Field(..., min_length=1, max_length=20)
    trainName: str = Field(..., min_length=1, max_length=120)
    scheduledTime: datetime
    reportedDelayMinutes: int | None = Field(default=0, ge=0, le=1440)
    delayUpdatedAt: datetime | None = None

    @field_validator("trainNumber", "trainName")
    @classmethod
    def strip_text(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty")
        return cleaned


class JourneyCreateRequest(BaseModel):
    origin: str = Field(..., min_length=2, max_length=10)
    destination: str = Field(..., min_length=2, max_length=10)
    connectingStation: str = Field(..., min_length=2, max_length=10)
    travelDate: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    incomingTrain: TrainLegInput
    onwardTrain: TrainLegInput
    requiredTransferMinutes: int = Field(default=20, ge=5, le=240)
    mobilityExtraMinutes: int = Field(default=0, ge=0, le=120)
    platformUncertaintyMinutes: int = Field(default=0, ge=0, le=60)
    sourceMode: Literal["DEMO", "MANUAL"] = "MANUAL"
    scenarioId: str | None = None

    @field_validator("travelDate")
    @classmethod
    def validate_calendar_date(cls, v: str) -> str:
        datetime.strptime(v, "%Y-%m-%d")
        return v


class JourneyUpdateRequest(BaseModel):
    incomingDelayMinutes: int | None = Field(default=None, ge=0, le=1440)
    incomingDelayUpdatedAt: datetime | None = None
    onwardDelayMinutes: int | None = Field(default=None, ge=0, le=1440)
    requiredTransferMinutes: int | None = Field(default=None, ge=5, le=240)
    mobilityExtraMinutes: int | None = Field(default=None, ge=0, le=120)
    platformUncertaintyMinutes: int | None = Field(default=None, ge=0, le=60)
    monitoringEnabled: bool | None = None


class WeatherSnapshot(BaseModel):
    stationCode: str
    stationName: str
    visibilityMeters: float | None = None
    weatherCode: int | None = None
    weatherLabel: str = "Unavailable"
    temperatureC: float | None = None
    humidityPct: float | None = None
    dewPointC: float | None = None
    windSpeedKmh: float | None = None
    forecastTimestamp: datetime | None = None
    sourceMetadata: SourceMetadata


class FogAssessment(BaseModel):
    visibilityCategory: VisibilityCategory
    visibilityKm: float | None = None
    fogRiskContribution: Literal["NONE", "LOW", "MODERATE", "HIGH", "UNKNOWN"]
    forecastTrend: str
    summary: str
    sourceMetadata: SourceMetadata


class RiskFactor(BaseModel):
    code: str
    label: str
    impact: Literal["POSITIVE", "NEUTRAL", "WARNING", "CRITICAL"]
    detail: str


class RiskAssessment(BaseModel):
    assessmentId: str
    journeyId: str
    riskLevel: RiskLevel
    confidenceLevel: ConfidenceLevel
    heuristicRiskIndex: int | None = Field(
        default=None,
        ge=0,
        le=100,
        description="Heuristic index (0-100), NOT a statistical probability. Null when risk is UNKNOWN.",
    )
    scheduledArrivalUtc: datetime
    effectiveArrivalUtc: datetime | None = None
    earliestPlausibleArrivalUtc: datetime | None = None
    latestPlausibleArrivalUtc: datetime | None = None
    onwardDepartureUtc: datetime
    effectiveOnwardDepartureUtc: datetime
    requiredTransferMinutes: int
    nominalBufferMinutes: int | None = None
    conservativeBufferMinutes: int | None = None
    uncertaintyAssumptionNote: str = (
        "Arrival uncertainty margins are heuristic assumptions based on update age and visibility, "
        "not statistically calibrated railway delay distributions."
    )
    explanation: str
    topFactors: list[RiskFactor]
    dataQualityWarnings: list[str]
    recommendedActions: list[str]
    railwaySourceMetadata: SourceMetadata
    fogAssessment: FogAssessment
    weatherSnapshot: WeatherSnapshot | None = None
    calculatedAtUtc: datetime
    algorithmVersion: str = "1.0.0"


class AlternativeJourney(BaseModel):
    trainNumber: str
    trainName: str
    fromStation: str
    toStation: str
    departureUtc: datetime
    arrivalUtc: datetime
    durationMinutes: int
    transferBufferMinutes: int
    direct: bool = True
    availabilityLabel: str = "Schedule-based alternative — availability not verified"
    officialEnquiryUrl: str = "https://www.irctc.co.in/nget/train-search"
    sourceMetadata: SourceMetadata
    recommendationReason: str


class AlertRecord(BaseModel):
    alertId: str
    journeyId: str
    eventType: AlertEventType
    previousRisk: RiskLevel | None = None
    currentRisk: RiskLevel
    message: str
    deliveryStatus: Literal["IN_APP_RECORDED", "SNS_PUBLISHED", "SNS_FAILED", "SKIPPED_COOLDOWN"]
    deduplicationKey: str
    createdAtUtc: datetime


class NotificationPreferences(BaseModel):
    journeyId: str
    inAppEnabled: bool = True
    emailEnabled: bool = False
    emailAddress: str | None = Field(default=None, max_length=120)
    cooldownMinutes: int = Field(default=30, ge=1, le=1440)
    snsSubscriptionStatus: Literal["NOT_CONFIGURED", "PENDING_CONFIRMATION", "CONFIRMED"] = "NOT_CONFIGURED"


class MonitoringToggleRequest(BaseModel):
    enabled: bool
    emailEnabled: bool = False
    emailAddress: str | None = Field(default=None, max_length=120)
    cooldownMinutes: int = Field(default=30, ge=1, le=1440)


class JourneyRecord(BaseModel):
    journeyId: str
    origin: str
    destination: str
    connectingStation: str
    travelDate: str
    incomingTrain: TrainLegInput
    onwardTrain: TrainLegInput
    requiredTransferMinutes: int
    mobilityExtraMinutes: int
    platformUncertaintyMinutes: int
    sourceMode: Literal["DEMO", "MANUAL"]
    scenarioId: str | None = None
    demoStepIndex: int = 0
    monitoringEnabled: bool = False
    createdAtUtc: datetime
    updatedAtUtc: datetime
    expiresAtEpoch: int
    latestAssessment: RiskAssessment | None = None


class DemoScenarioSummary(BaseModel):
    scenarioId: str
    label: str
    description: str
    origin: str
    connectingStation: str
    destination: str
    travelDate: str
    weatherMode: str
    isSimulated: bool = True
    canAdvance: bool = False
    advanceStepCount: int = 0


class JourneyDetailResponse(BaseModel):
    journey: JourneyRecord
    assessment: RiskAssessment
    alternatives: list[AlternativeJourney]
    alerts: list[AlertRecord]
    preferences: NotificationPreferences


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: str = "fogguard-api"
    version: str = "1.0.0"
    storageBackend: str
    weatherProvider: str
    timestampUtc: datetime
    details: dict[str, Any] = Field(default_factory=dict)
