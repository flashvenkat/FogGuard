import { useEffect, useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { AlertCircle, Play, Train } from "lucide-react";
import { api } from "../services/api";
import type {
  DemoScenarioSummary,
  JourneyDetailResponse,
  StationInfo,
} from "../types/fogguard";

interface PlannerPageProps {
  onJourneyLoaded: (detail: JourneyDetailResponse) => void;
}

export function PlannerPage({ onJourneyLoaded }: PlannerPageProps) {
  const navigate = useNavigate();
  const [stations, setStations] = useState<StationInfo[]>([]);
  const [scenarios, setScenarios] = useState<DemoScenarioSummary[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [origin, setOrigin] = useState("NDLS");
  const [connectingStation, setConnectingStation] = useState("CNB");
  const [destination, setDestination] = useState("BSB");
  const [travelDate, setTravelDate] = useState("2026-12-20");

  const [incNumber, setIncNumber] = useState("12302");
  const [incName, setIncName] = useState("Howrah Rajdhani (Manual Entry)");
  const [incArrTime, setIncArrTime] = useState("2026-12-20T06:00");
  const [incDelay, setIncDelay] = useState("35");

  const [onwNumber, setOnwNumber] = useState("12560");
  const [onwName, setOnwName] = useState("Shiv Ganga Express (Manual Entry)");
  const [onwDepTime, setOnwDepTime] = useState("2026-12-20T07:30");
  const [onwDelay, setOnwDelay] = useState("0");

  const [transferMins, setTransferMins] = useState("20");
  const [mobilityMins, setMobilityMins] = useState("0");

  useEffect(() => {
    Promise.all([api.getStations(), api.getDemoScenarios()])
      .then(([st, sc]) => {
        setStations(st);
        setScenarios(sc);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load reference data"));
  }, []);

  async function handleStartScenario(scenarioId: string) {
    setLoading(true);
    setError(null);
    try {
      const detail = await api.startDemoScenario(scenarioId);
      onJourneyLoaded(detail);
      navigate(`/dashboard/${detail.journey.journeyId}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to start demo scenario");
    } finally {
      setLoading(false);
    }
  }

  async function handleManualSubmit(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const detail = await api.createJourney({
        origin,
        connectingStation,
        destination,
        travelDate,
        requiredTransferMinutes: Number(transferMins),
        mobilityExtraMinutes: Number(mobilityMins),
        platformUncertaintyMinutes: 0,
        sourceMode: "MANUAL",
        incomingTrain: {
          trainNumber: incNumber,
          trainName: incName,
          scheduledTime: `${incArrTime}:00+05:30`,
          reportedDelayMinutes: incDelay === "" ? null : Number(incDelay),
          delayUpdatedAt: incDelay === "" ? null : new Date().toISOString(),
        },
        onwardTrain: {
          trainNumber: onwNumber,
          trainName: onwName,
          scheduledTime: `${onwDepTime}:00+05:30`,
          reportedDelayMinutes: Number(onwDelay || 0),
          delayUpdatedAt: new Date().toISOString(),
        },
      });
      onJourneyLoaded(detail);
      navigate(`/dashboard/${detail.journey.journeyId}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create journey");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="mx-auto max-w-7xl px-4 py-8 space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-white">Journey Planner & Demo Scenarios</h1>
        <p className="mt-1 text-sm text-slate-300">
          Select a deterministic synthetic winter scenario for evaluation, or enter your own
          train timings and reported delay from official NTES.
        </p>
      </div>

      {error && (
        <div
          role="alert"
          className="flex items-center gap-2 rounded-lg border border-red-500/60 bg-red-950/70 p-3 text-sm text-red-200"
        >
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-sky-300">
            Synthetic Demonstration Scenarios (6 Scenarios)
          </h2>
          <span className="rounded border border-amber-500/50 bg-amber-950/50 px-2 py-0.5 text-xs font-medium text-amber-300">
            SYNTHETIC DEMO DATA
          </span>
        </div>

        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {scenarios.map((s) => (
            <div
              key={s.scenarioId}
              className="flex flex-col justify-between rounded-xl border border-slate-800 bg-[#102338] p-5"
            >
              <div className="space-y-2">
                <div className="flex items-center justify-between text-xs text-sky-300">
                  <span className="font-mono font-semibold">
                    {s.origin} → {s.connectingStation} → {s.destination}
                  </span>
                </div>
                <h3 className="text-base font-semibold text-white">{s.label}</h3>
                <p className="text-xs leading-relaxed text-slate-300">{s.description}</p>
              </div>
              <button
                type="button"
                disabled={loading}
                onClick={() => handleStartScenario(s.scenarioId)}
                className="mt-4 inline-flex items-center justify-center gap-2 rounded-lg bg-[#72C7F4] px-3 py-2 text-xs font-semibold text-[#081421] hover:bg-sky-300 focus:outline-none focus:ring-2 focus:ring-sky-400 disabled:opacity-50"
              >
                <Play className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Launch Scenario</span>
              </button>
            </div>
          ))}
        </div>
      </section>

      <section className="rounded-xl border border-slate-800 bg-[#102338] p-6">
        <div className="mb-5 flex items-center gap-2">
          <Train className="h-5 w-5 text-sky-400" aria-hidden="true" />
          <h2 className="text-lg font-semibold text-white">Manual Connecting Journey Entry</h2>
        </div>

        <form onSubmit={handleManualSubmit} className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <label className="block text-xs font-medium text-slate-300">
              Origin Station
              <select
                value={origin}
                onChange={(e) => setOrigin(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-[#081421] px-3 py-2 text-sm text-white"
              >
                {stations.map((st) => (
                  <option key={st.code} value={st.code}>
                    {st.code} — {st.name}
                  </option>
                ))}
              </select>
            </label>

            <label className="block text-xs font-medium text-slate-300">
              Connecting Junction
              <select
                value={connectingStation}
                onChange={(e) => setConnectingStation(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-[#081421] px-3 py-2 text-sm text-white"
              >
                {stations.map((st) => (
                  <option key={st.code} value={st.code}>
                    {st.code} — {st.name}
                  </option>
                ))}
              </select>
            </label>

            <label className="block text-xs font-medium text-slate-300">
              Final Destination
              <select
                value={destination}
                onChange={(e) => setDestination(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-[#081421] px-3 py-2 text-sm text-white"
              >
                {stations.map((st) => (
                  <option key={st.code} value={st.code}>
                    {st.code} — {st.name}
                  </option>
                ))}
              </select>
            </label>

            <label className="block text-xs font-medium text-slate-300">
              Travel Date
              <input
                type="date"
                value={travelDate}
                onChange={(e) => setTravelDate(e.target.value)}
                required
                className="mt-1 w-full rounded-lg border border-slate-700 bg-[#081421] px-3 py-2 text-sm text-white"
              />
            </label>
          </div>

          <div className="grid gap-6 md:grid-cols-2">
            <fieldset className="space-y-3 rounded-lg border border-slate-800 bg-[#081421]/60 p-4">
              <legend className="px-1 text-xs font-semibold uppercase tracking-wider text-sky-300">
                Incoming Train
              </legend>
              <div className="grid gap-3 sm:grid-cols-2">
                <label className="text-xs text-slate-300">
                  Train Number
                  <input
                    value={incNumber}
                    onChange={(e) => setIncNumber(e.target.value)}
                    required
                    className="mt-1 w-full rounded border border-slate-700 bg-[#081421] px-3 py-2 text-sm text-white"
                  />
                </label>
                <label className="text-xs text-slate-300">
                  Train Name
                  <input
                    value={incName}
                    onChange={(e) => setIncName(e.target.value)}
                    required
                    className="mt-1 w-full rounded border border-slate-700 bg-[#081421] px-3 py-2 text-sm text-white"
                  />
                </label>
                <label className="text-xs text-slate-300">
                  Scheduled Arrival (IST)
                  <input
                    type="datetime-local"
                    value={incArrTime}
                    onChange={(e) => setIncArrTime(e.target.value)}
                    required
                    className="mt-1 w-full rounded border border-slate-700 bg-[#081421] px-3 py-2 text-sm text-white"
                  />
                </label>
                <label className="text-xs text-slate-300">
                  Reported Delay (minutes, blank if unknown)
                  <input
                    type="number"
                    min={0}
                    max={1440}
                    value={incDelay}
                    onChange={(e) => setIncDelay(e.target.value)}
                    className="mt-1 w-full rounded border border-slate-700 bg-[#081421] px-3 py-2 text-sm text-white"
                  />
                </label>
              </div>
            </fieldset>

            <fieldset className="space-y-3 rounded-lg border border-slate-800 bg-[#081421]/60 p-4">
              <legend className="px-1 text-xs font-semibold uppercase tracking-wider text-emerald-300">
                Onward Connecting Train
              </legend>
              <div className="grid gap-3 sm:grid-cols-2">
                <label className="text-xs text-slate-300">
                  Train Number
                  <input
                    value={onwNumber}
                    onChange={(e) => setOnwNumber(e.target.value)}
                    required
                    className="mt-1 w-full rounded border border-slate-700 bg-[#081421] px-3 py-2 text-sm text-white"
                  />
                </label>
                <label className="text-xs text-slate-300">
                  Train Name
                  <input
                    value={onwName}
                    onChange={(e) => setOnwName(e.target.value)}
                    required
                    className="mt-1 w-full rounded border border-slate-700 bg-[#081421] px-3 py-2 text-sm text-white"
                  />
                </label>
                <label className="text-xs text-slate-300">
                  Scheduled Departure (IST)
                  <input
                    type="datetime-local"
                    value={onwDepTime}
                    onChange={(e) => setOnwDepTime(e.target.value)}
                    required
                    className="mt-1 w-full rounded border border-slate-700 bg-[#081421] px-3 py-2 text-sm text-white"
                  />
                </label>
                <label className="text-xs text-slate-300">
                  Onward Delay (minutes)
                  <input
                    type="number"
                    min={0}
                    max={1440}
                    value={onwDelay}
                    onChange={(e) => setOnwDelay(e.target.value)}
                    className="mt-1 w-full rounded border border-slate-700 bg-[#081421] px-3 py-2 text-sm text-white"
                  />
                </label>
              </div>
            </fieldset>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <label className="text-xs text-slate-300">
              Station Transfer Time Required (minutes)
              <input
                type="number"
                min={5}
                max={240}
                value={transferMins}
                onChange={(e) => setTransferMins(e.target.value)}
                className="mt-1 w-full rounded border border-slate-700 bg-[#081421] px-3 py-2 text-sm text-white"
              />
            </label>
            <label className="text-xs text-slate-300">
              Additional Mobility / Luggage Buffer (minutes)
              <input
                type="number"
                min={0}
                max={120}
                value={mobilityMins}
                onChange={(e) => setMobilityMins(e.target.value)}
                className="mt-1 w-full rounded border border-slate-700 bg-[#081421] px-3 py-2 text-sm text-white"
              />
            </label>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="rounded-lg bg-[#72C7F4] px-6 py-2.5 text-sm font-semibold text-[#081421] hover:bg-sky-300 focus:outline-none focus:ring-2 focus:ring-sky-400 disabled:opacity-50"
          >
            {loading ? "Assessing Connection..." : "Assess Connection Risk"}
          </button>
        </form>
      </section>
    </main>
  );
}
