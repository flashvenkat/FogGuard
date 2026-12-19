export type SourceType = "LIVE" | "CACHED" | "MANUAL" | "DEMO" | "UNAVAILABLE";
export type FreshnessLevel = "RECENT" | "AGING" | "STALE" | "UNKNOWN";
export type VisibilityCategory = "GOOD" | "REDUCED" | "POOR" | "VERY_POOR" | "UNAVAILABLE";
export type RiskLevel = "LOW" | "MODERATE" | "HIGH" | "CRITICAL" | "UNKNOWN";
export type ConfidenceLevel = "HIGH" | "MEDIUM" | "LOW" | "INSUFFICIENT_DATA";
export type AlertEventType =
  | "RISK_INCREASED"
  | "RISK_CRITICAL"
  | "DELAY_UPDATED"
  | "ALTERNATIVE_FOUND"
  | "DATA_STALE"
  | "MONITORING_COMPLETED";

export interface SourceMetadata {
  source: string;
  sourceType: SourceType;
  observedAt: string | null;
  retrievedAt: string;
  isSimulated: boolean;
  freshness: FreshnessLevel;
  ageMinutes: number | null;
  qualityNotes: string[];
}

export interface StationInfo {
  code: string;
  name: string;
  city: string;
  state: string;
  lat: number;
  lon: number;
  defaultTransferMinutes: number;
  fogProne: boolean;
}

export interface TrainLegInput {
  trainNumber: string;
  trainName: string;
  scheduledTime: string;
  reportedDelayMinutes: number | null;
  delayUpdatedAt: string | null;
}

export interface JourneyCreateRequest {
  origin: string;
  destination: string;
  connectingStation: string;
  travelDate: string;
  incomingTrain: TrainLegInput;
  onwardTrain: TrainLegInput;
  requiredTransferMinutes: number;
  mobilityExtraMinutes: number;
  platformUncertaintyMinutes: number;
  sourceMode: "DEMO" | "MANUAL";
  scenarioId?: string | null;
  ownerId?: string;
}

export interface WeatherSnapshot {
  stationCode: string;
  stationName: string;
  visibilityMeters: number | null;
  weatherCode: number | null;
  weatherLabel: string;
  temperatureC: number | null;
  humidityPct: number | null;
  dewPointC: number | null;
  windSpeedKmh: number | null;
  forecastTimestamp: string | null;
  sourceMetadata: SourceMetadata;
}

export interface FogAssessment {
  visibilityCategory: VisibilityCategory;
  visibilityKm: number | null;
  fogRiskContribution: "NONE" | "LOW" | "MODERATE" | "HIGH" | "UNKNOWN";
  forecastTrend: string;
  summary: string;
  sourceMetadata: SourceMetadata;
}

export interface RiskFactor {
  code: string;
  label: string;
  impact: "POSITIVE" | "NEUTRAL" | "WARNING" | "CRITICAL";
  detail: string;
}

export interface RiskAssessment {
  assessmentId: string;
  journeyId: string;
  riskLevel: RiskLevel;
  confidenceLevel: ConfidenceLevel;
  heuristicRiskIndex: number | null;
  scheduledArrivalUtc: string;
  effectiveArrivalUtc: string | null;
  earliestPlausibleArrivalUtc: string | null;
  latestPlausibleArrivalUtc: string | null;
  onwardDepartureUtc: string;
  effectiveOnwardDepartureUtc: string;
  requiredTransferMinutes: number;
  nominalBufferMinutes: number | null;
  conservativeBufferMinutes: number | null;
  uncertaintyAssumptionNote?: string;
  explanation: string;
  topFactors: RiskFactor[];
  dataQualityWarnings: string[];
  recommendedActions: string[];
  railwaySourceMetadata: SourceMetadata;
  fogAssessment: FogAssessment;
  weatherSnapshot: WeatherSnapshot | null;
  calculatedAtUtc: string;
  algorithmVersion: string;
}

export interface AlternativeJourney {
  trainNumber: string;
  trainName: string;
  fromStation: string;
  toStation: string;
  departureUtc: string;
  arrivalUtc: string;
  durationMinutes: number;
  transferBufferMinutes: number;
  direct: boolean;
  availabilityLabel: string;
  officialEnquiryUrl: string;
  sourceMetadata: SourceMetadata;
  recommendationReason: string;
}

export interface AlertRecord {
  alertId: string;
  journeyId: string;
  eventType: AlertEventType;
  previousRisk: RiskLevel | null;
  currentRisk: RiskLevel;
  message: string;
  deliveryStatus: "IN_APP_RECORDED" | "SNS_PUBLISHED" | "SNS_FAILED" | "SKIPPED_COOLDOWN";
  deduplicationKey: string;
  createdAtUtc: string;
}

export interface NotificationPreferences {
  journeyId: string;
  inAppEnabled: boolean;
  emailEnabled: boolean;
  emailAddress: string | null;
  cooldownMinutes: number;
  snsSubscriptionStatus: "NOT_CONFIGURED" | "PENDING_CONFIRMATION" | "CONFIRMED";
}

export interface JourneyRecord {
  journeyId: string;
  ownerId: string;
  origin: string;
  destination: string;
  connectingStation: string;
  travelDate: string;
  incomingTrain: TrainLegInput;
  onwardTrain: TrainLegInput;
  requiredTransferMinutes: number;
  mobilityExtraMinutes: number;
  platformUncertaintyMinutes: number;
  sourceMode: "DEMO" | "MANUAL";
  scenarioId: string | null;
  monitoringEnabled: boolean;
  createdAtUtc: string;
  updatedAtUtc: string;
  expiresAtEpoch: number;
}

export interface JourneyDetailResponse {
  journey: JourneyRecord;
  assessment: RiskAssessment;
  alternatives: AlternativeJourney[];
  alerts: AlertRecord[];
  preferences: NotificationPreferences;
}

export interface DemoScenarioSummary {
  scenarioId: string;
  label: string;
  description: string;
  origin: string;
  connectingStation: string;
  destination: string;
  travelDate: string;
  weatherMode: string;
  isSimulated: boolean;
  canAdvance: boolean;
  advanceStepCount: number;
}
