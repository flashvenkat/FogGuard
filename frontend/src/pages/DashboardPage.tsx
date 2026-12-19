import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  AlertTriangle,
  Bell,
  CloudFog,
  ExternalLink,
  RefreshCw,
  Train,
} from "lucide-react";
import { api } from "../services/api";
import type { JourneyDetailResponse } from "../types/fogguard";
import { ConfidenceBadge, RiskBadge } from "../components/RiskBadge";
import { SourceBadge } from "../components/SourceBadge";
import { TransferTimeline } from "../components/TransferTimeline";
import { formatIstTime, formatMinutes } from "../utils/time";
import { TRANSLATIONS, type LangCode } from "../utils/i18n";

interface DashboardPageProps {
  lang: LangCode;
  activeDetail: JourneyDetailResponse | null;
  onJourneyLoaded: (detail: JourneyDetailResponse) => void;
}

export function DashboardPage({
  lang,
  activeDetail,
  onJourneyLoaded,
}: DashboardPageProps) {
  const t = TRANSLATIONS[lang];
  const { journeyId } = useParams<{ journeyId?: string }>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (journeyId && (!activeDetail || activeDetail.journey.journeyId !== journeyId)) {
      setBusy(true);
      api
        .getJourney(journeyId)
        .then(onJourneyLoaded)
        .catch((e) => setError(e instanceof Error ? e.message : "Failed to load journey"))
        .finally(() => setBusy(false));
    }
  }, [journeyId, activeDetail, onJourneyLoaded]);

  if (!activeDetail) {
    return (
      <main className="mx-auto max-w-4xl px-4 py-12 text-center space-y-4">
        <h1 className="text-2xl font-bold text-white">No Active Journey Selected</h1>
        <p className="text-sm text-slate-300">
          Launch one of the 6 winter demonstration scenarios or enter a manual connecting journey.
        </p>
        <Link
          to="/planner"
          className="inline-flex items-center rounded-lg bg-[#72C7F4] px-5 py-2.5 text-sm font-semibold text-[#081421]"
        >
          Go to Journey Planner
        </Link>
      </main>
    );
  }

  const { journey, assessment, alternatives, alerts } = activeDetail;

  async function handleAdvanceDemo() {
    if (!journey.scenarioId) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await api.advanceDemoScenario(journey.scenarioId, journey.journeyId);
      onJourneyLoaded(updated);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not advance scenario");
    } finally {
      setBusy(false);
    }
  }

  async function handleToggleMonitoring() {
    setBusy(true);
    setError(null);
    try {
      const updated = await api.toggleMonitoring(
        journey.journeyId,
        !journey.monitoringEnabled
      );
      onJourneyLoaded(updated);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Monitoring update failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto max-w-7xl px-4 py-8 space-y-6">
      {error && (
        <div role="alert" className="rounded-lg border border-red-500/60 bg-red-950/70 p-3 text-sm text-red-200">
          {error}
        </div>
      )}

      {/* Header Summary */}
      <section className="rounded-xl border border-slate-800 bg-[#102338] p-6 space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2 text-xs text-sky-300">
              <span className="font-mono font-semibold">
                {journey.origin} → {journey.connectingStation} → {journey.destination}
              </span>
              <span>•</span>
              <span>{journey.travelDate}</span>
              {journey.sourceMode === "DEMO" && (
                <span className="rounded border border-amber-500/50 bg-amber-950/60 px-2 py-0.5 font-semibold text-amber-300">
                  SYNTHETIC DEMO
                </span>
              )}
            </div>
            <h1 className="mt-1 text-2xl font-bold text-white">
              Journey Intelligence Dashboard
            </h1>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <RiskBadge level={assessment.riskLevel} />
            <ConfidenceBadge level={assessment.confidenceLevel} />
          </div>
        </div>

        <p className="text-sm leading-relaxed text-slate-200">{assessment.explanation}</p>

        {assessment.recommendedActions.length > 0 && (
          <div className="rounded-lg border border-sky-500/40 bg-[#081421]/80 p-4 space-y-1.5">
            <div className="text-xs font-semibold uppercase tracking-wider text-sky-300">
              Recommended Next Action
            </div>
            <ul className="space-y-1 text-sm text-slate-100">
              {assessment.recommendedActions.map((act) => (
                <li key={act}>• {act}</li>
              ))}
            </ul>
          </div>
        )}

        <div className="flex flex-wrap items-center gap-3 pt-1">
          {journey.scenarioId && (
            <button
              type="button"
              disabled={busy}
              onClick={handleAdvanceDemo}
              className="inline-flex items-center gap-2 rounded-lg bg-[#72C7F4] px-4 py-2 text-xs font-semibold text-[#081421] hover:bg-sky-300 disabled:opacity-50"
            >
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              <span>{t.simulateDelay}</span>
            </button>
          )}

          <button
            type="button"
            disabled={busy}
            onClick={handleToggleMonitoring}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-600 bg-[#081421] px-4 py-2 text-xs font-semibold text-slate-100 hover:border-sky-400 disabled:opacity-50"
          >
            <Bell className="h-3.5 w-3.5 text-sky-400" aria-hidden="true" />
            <span>
              {journey.monitoringEnabled ? t.disableMonitoring : t.enableMonitoring}
            </span>
          </button>
        </div>
      </section>

      {/* Key Metrics */}
      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-800 bg-[#102338] p-4">
          <div className="text-xs text-slate-400">{t.nominalBuffer}</div>
          <div className="mt-1 text-2xl font-bold text-white">
            {assessment.nominalBufferMinutes !== null
              ? formatMinutes(assessment.nominalBufferMinutes)
              : "Unavailable"}
          </div>
          <div className="mt-1 text-xs text-slate-400">
            After {assessment.requiredTransferMinutes}m transfer
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#102338] p-4">
          <div className="text-xs text-slate-400">{t.conservativeBuffer}</div>
          <div className="mt-1 text-2xl font-bold text-white">
            {assessment.conservativeBufferMinutes !== null
              ? formatMinutes(assessment.conservativeBufferMinutes)
              : "Unavailable"}
          </div>
          <div className="mt-1 text-xs text-slate-400">
            Using latest plausible arrival
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#102338] p-4">
          <div className="text-xs text-slate-400">Estimated Arrival Window</div>
          {assessment.earliestPlausibleArrivalUtc && assessment.latestPlausibleArrivalUtc ? (
            <>
              <div className="mt-1 text-sm font-semibold text-white">
                {formatIstTime(assessment.earliestPlausibleArrivalUtc)}
              </div>
              <div className="text-xs text-slate-300">
                to {formatIstTime(assessment.latestPlausibleArrivalUtc)}
              </div>
            </>
          ) : (
            <div className="mt-1 text-sm font-semibold text-slate-300">Unavailable</div>
          )}
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#102338] p-4">
          <div className="text-xs text-slate-400">Heuristic Risk Index</div>
          <div className="mt-1 text-2xl font-bold text-white">
            {assessment.heuristicRiskIndex !== null
              ? `${assessment.heuristicRiskIndex} / 100`
              : "Unavailable"}
          </div>
          <div className="mt-1 text-[11px] text-slate-400">
            Heuristic index (not a probability)
          </div>
        </div>
      </section>

      {/* Train Cards + Timeline */}
      <section className="grid gap-6 lg:grid-cols-2">
        <div className="space-y-4">
          <div className="rounded-xl border border-slate-800 bg-[#102338] p-5 space-y-2">
            <div className="flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-sky-300">
                <Train className="h-4 w-4" /> Incoming Train
              </span>
              <span className="font-mono text-xs text-slate-300">
                #{journey.incomingTrain.trainNumber}
              </span>
            </div>
            <div className="text-base font-semibold text-white">
              {journey.incomingTrain.trainName}
            </div>
            <div className="text-xs text-slate-300">
              Scheduled Arrival: {formatIstTime(assessment.scheduledArrivalUtc)} • Reported
              Delay:{" "}
              <strong className="text-white">
                {journey.incomingTrain.reportedDelayMinutes ?? "Unknown"} min
              </strong>
            </div>
            <SourceBadge meta={assessment.railwaySourceMetadata} />
          </div>

          <div className="rounded-xl border border-slate-800 bg-[#102338] p-5 space-y-2">
            <div className="flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-emerald-300">
                <Train className="h-4 w-4" /> Onward Connecting Train
              </span>
              <span className="font-mono text-xs text-slate-300">
                #{journey.onwardTrain.trainNumber}
              </span>
            </div>
            <div className="text-base font-semibold text-white">
              {journey.onwardTrain.trainName}
            </div>
            <div className="text-xs text-slate-300">
              Scheduled Departure: {formatIstTime(assessment.onwardDepartureUtc)} • Onward
              Delay: {journey.onwardTrain.reportedDelayMinutes ?? 0} min
            </div>
          </div>
        </div>

        <TransferTimeline assessment={assessment} />
      </section>

      {/* Weather & Explainable Factors */}
      <section className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-[#102338] p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="inline-flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-sky-300">
              <CloudFog className="h-4 w-4" /> Weather & Visibility ({journey.connectingStation})
            </h2>
            <span className="rounded border border-slate-700 px-2 py-0.5 text-xs text-slate-200">
              {assessment.fogAssessment.visibilityCategory.replace("_", " ")}
            </span>
          </div>
          <p className="text-sm text-slate-200">{assessment.fogAssessment.summary}</p>
          {assessment.weatherSnapshot && (
            <div className="grid grid-cols-3 gap-2 rounded-lg bg-[#081421]/70 p-3 text-xs">
              <div>
                <div className="text-slate-400">Visibility</div>
                <div className="font-semibold text-white">
                  {assessment.weatherSnapshot.visibilityMeters !== null
                    ? `${assessment.weatherSnapshot.visibilityMeters} m`
                    : "N/A"}
                </div>
              </div>
              <div>
                <div className="text-slate-400">Temp / Humidity</div>
                <div className="font-semibold text-white">
                  {assessment.weatherSnapshot.temperatureC ?? "—"}°C /{" "}
                  {assessment.weatherSnapshot.humidityPct ?? "—"}%
                </div>
              </div>
              <div>
                <div className="text-slate-400">Condition</div>
                <div className="font-semibold text-white">
                  {assessment.weatherSnapshot.weatherLabel}
                </div>
              </div>
            </div>
          )}
          <SourceBadge meta={assessment.fogAssessment.sourceMetadata} />
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#102338] p-5 space-y-3">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-sky-300">
            Explainable Risk Factors & Warnings
          </h2>
          <ul className="space-y-2">
            {assessment.topFactors.map((f) => (
              <li key={f.code} className="rounded-lg bg-[#081421]/70 p-3 text-xs">
                <div className="font-semibold text-white">{f.label}</div>
                <div className="mt-0.5 text-slate-300">{f.detail}</div>
              </li>
            ))}
          </ul>
          {assessment.dataQualityWarnings.length > 0 && (
            <div className="rounded-lg border border-amber-500/50 bg-amber-950/40 p-3 text-xs text-amber-200 space-y-1">
              <div className="inline-flex items-center gap-1.5 font-semibold">
                <AlertTriangle className="h-3.5 w-3.5" /> Data Quality Warnings
              </div>
              {assessment.dataQualityWarnings.map((w) => (
                <div key={w}>• {w}</div>
              ))}
            </div>
          )}
        </div>
      </section>

      {/* Alternatives & Alerts Preview */}
      <section className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-[#102338] p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-sky-300">
              Alternative Journeys ({alternatives.length})
            </h2>
            <Link to="/alternatives" className="text-xs text-sky-300 hover:underline">
              View All
            </Link>
          </div>
          {alternatives.length === 0 ? (
            <p className="text-xs text-slate-400">
              No feasible schedule-based alternatives found in the current dataset for this corridor.
            </p>
          ) : (
            <ul className="space-y-2">
              {alternatives.slice(0, 2).map((alt) => (
                <li key={alt.trainNumber} className="rounded-lg bg-[#081421]/70 p-3 text-xs space-y-1">
                  <div className="flex items-center justify-between font-semibold text-white">
                    <span>
                      #{alt.trainNumber} {alt.trainName}
                    </span>
                    <span className="text-emerald-300">+{alt.transferBufferMinutes}m buffer</span>
                  </div>
                  <div className="text-slate-300">
                    Departs {formatIstTime(alt.departureUtc)} → Arrives{" "}
                    {formatIstTime(alt.arrivalUtc)}
                  </div>
                  <div className="flex items-center justify-between text-[11px] text-amber-300">
                    <span>{alt.availabilityLabel}</span>
                    <a
                      href={alt.officialEnquiryUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-sky-300 hover:underline"
                    >
                      IRCTC <ExternalLink className="h-3 w-3" />
                    </a>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#102338] p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-sky-300">
              Recent Monitoring Alerts ({alerts.length})
            </h2>
            <Link to="/monitoring" className="text-xs text-sky-300 hover:underline">
              Manage Monitoring
            </Link>
          </div>
          {alerts.length === 0 ? (
            <p className="text-xs text-slate-400">
              No alerts recorded yet. Enable monitoring or simulate a delay update to generate alerts.
            </p>
          ) : (
            <ul className="space-y-2">
              {alerts.slice(0, 3).map((al) => (
                <li key={al.alertId} className="rounded-lg bg-[#081421]/70 p-3 text-xs space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-amber-300">{al.eventType}</span>
                    <span className="text-slate-400">{al.deliveryStatus}</span>
                  </div>
                  <p className="text-slate-200">{al.message}</p>
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>
    </main>
  );
}
