import { useState } from "react";
import { Link } from "react-router-dom";
import { Bell, Play } from "lucide-react";
import { api } from "../services/api";
import type { JourneyDetailResponse } from "../types/fogguard";
import { formatIstTime } from "../utils/time";

interface MonitoringPageProps {
  activeDetail: JourneyDetailResponse | null;
  onJourneyLoaded: (detail: JourneyDetailResponse) => void;
}

export function MonitoringPage({ activeDetail, onJourneyLoaded }: MonitoringPageProps) {
  const [emailEnabled, setEmailEnabled] = useState(
    activeDetail?.preferences.emailEnabled ?? false
  );
  const [emailAddress, setEmailAddress] = useState(
    activeDetail?.preferences.emailAddress ?? ""
  );
  const [cooldown, setCooldown] = useState(
    String(activeDetail?.preferences.cooldownMinutes ?? 30)
  );
  const [busy, setBusy] = useState(false);
  const [sweepMsg, setSweepMsg] = useState<string | null>(null);

  if (!activeDetail) {
    return (
      <main className="mx-auto max-w-4xl px-4 py-12 text-center space-y-4">
        <h1 className="text-2xl font-bold text-white">Alerts & Monitoring</h1>
        <p className="text-sm text-slate-300">
          Start a journey in the planner to configure monitoring and view alert history.
        </p>
        <Link
          to="/planner"
          className="inline-flex rounded-lg bg-[#72C7F4] px-5 py-2.5 text-sm font-semibold text-[#081421]"
        >
          Open Planner
        </Link>
      </main>
    );
  }

  const { journey, alerts } = activeDetail;

  async function handleSaveMonitoring(enable: boolean) {
    setBusy(true);
    setSweepMsg(null);
    try {
      const updated = await api.toggleMonitoring(
        journey.journeyId,
        enable,
        emailEnabled,
        emailEnabled && emailAddress ? emailAddress : null,
        Number(cooldown) || 30
      );
      onJourneyLoaded(updated);
    } finally {
      setBusy(false);
    }
  }

  async function handleManualSweep() {
    setBusy(true);
    setSweepMsg(null);
    try {
      const generated = await api.runMonitoringSweep();
      const refreshed = await api.getJourney(journey.journeyId);
      onJourneyLoaded(refreshed);
      setSweepMsg(`Monitoring sweep completed (${generated.length} new alert(s) generated).`);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto max-w-5xl px-4 py-8 space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Alerts & AWS Monitoring Workflow</h1>
        <p className="mt-1 text-sm text-slate-300">
          In production, Amazon EventBridge triggers scheduled reassessment via AWS Lambda and
          publishes confirmed email alerts through Amazon SNS.
        </p>
      </div>

      <section className="rounded-xl border border-slate-800 bg-[#102338] p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Bell className="h-5 w-5 text-sky-400" />
            <h2 className="text-lg font-semibold text-white">
              Monitoring Status:{" "}
              <span className={journey.monitoringEnabled ? "text-emerald-300" : "text-slate-400"}>
                {journey.monitoringEnabled ? "ACTIVE" : "PAUSED"}
              </span>
            </h2>
          </div>

          <button
            type="button"
            disabled={busy}
            onClick={handleManualSweep}
            className="inline-flex items-center gap-2 rounded-lg border border-sky-500/50 bg-sky-950/60 px-3 py-2 text-xs font-semibold text-sky-200 hover:bg-sky-900 disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" />
            <span>Trigger Monitoring Sweep Now</span>
          </button>
        </div>

        {sweepMsg && (
          <div className="rounded-lg border border-emerald-500/50 bg-emerald-950/50 p-3 text-xs text-emerald-200">
            {sweepMsg}
          </div>
        )}

        <div className="grid gap-4 sm:grid-cols-3">
          <label className="flex items-center gap-2 text-xs text-slate-200">
            <input
              type="checkbox"
              checked={emailEnabled}
              onChange={(e) => setEmailEnabled(e.target.checked)}
              className="h-4 w-4 rounded border-slate-600"
            />
            <span>Enable AWS SNS Email Alerts (requires confirmed subscription)</span>
          </label>

          <label className="text-xs text-slate-300">
            Email Address (Optional)
            <input
              type="email"
              value={emailAddress}
              onChange={(e) => setEmailAddress(e.target.value)}
              placeholder="passenger@example.com"
              className="mt-1 w-full rounded border border-slate-700 bg-[#081421] px-3 py-1.5 text-sm text-white"
            />
          </label>

          <label className="text-xs text-slate-300">
            Alert Cooldown (minutes)
            <input
              type="number"
              min={1}
              max={1440}
              value={cooldown}
              onChange={(e) => setCooldown(e.target.value)}
              className="mt-1 w-full rounded border border-slate-700 bg-[#081421] px-3 py-1.5 text-sm text-white"
            />
          </label>
        </div>

        <div className="flex gap-3">
          <button
            type="button"
            disabled={busy}
            onClick={() => handleSaveMonitoring(true)}
            className="rounded-lg bg-[#72C7F4] px-4 py-2 text-xs font-semibold text-[#081421] hover:bg-sky-300"
          >
            Save & Enable Monitoring
          </button>
          {journey.monitoringEnabled && (
            <button
              type="button"
              disabled={busy}
              onClick={() => handleSaveMonitoring(false)}
              className="rounded-lg border border-slate-600 bg-[#081421] px-4 py-2 text-xs font-semibold text-slate-200"
            >
              Pause Monitoring
            </button>
          )}
        </div>
      </section>

      <section className="rounded-xl border border-slate-800 bg-[#102338] p-6 space-y-4">
        <h2 className="text-lg font-semibold text-white">Alert History ({alerts.length})</h2>
        {alerts.length === 0 ? (
          <p className="text-sm text-slate-400">
            No alerts recorded yet for this journey.
          </p>
        ) : (
          <ul className="space-y-3">
            {alerts.map((al) => (
              <li
                key={al.alertId}
                className="rounded-lg border border-slate-800 bg-[#081421]/70 p-4 text-xs space-y-1.5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-semibold text-amber-300">
                    {al.eventType} ({al.previousRisk ?? "INITIAL"} → {al.currentRisk})
                  </span>
                  <span className="text-slate-400">
                    {formatIstTime(al.createdAtUtc)} • {al.deliveryStatus}
                  </span>
                </div>
                <p className="text-sm text-slate-200">{al.message}</p>
              </li>
            ))}
          </ul>
        )}
      </section>
    </main>
  );
}
