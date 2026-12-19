import { ExternalLink } from "lucide-react";
import { Link } from "react-router-dom";
import type { JourneyDetailResponse } from "../types/fogguard";
import { SourceBadge } from "../components/SourceBadge";
import { formatIstTime, formatMinutes } from "../utils/time";

export function AlternativesPage({
  activeDetail,
}: {
  activeDetail: JourneyDetailResponse | null;
}) {
  if (!activeDetail) {
    return (
      <main className="mx-auto max-w-4xl px-4 py-12 text-center space-y-4">
        <h1 className="text-2xl font-bold text-white">Alternative Journeys</h1>
        <p className="text-sm text-slate-300">
          Select a demo scenario or create a journey first to view alternative trains.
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

  const { journey, alternatives } = activeDetail;

  return (
    <main className="mx-auto max-w-5xl px-4 py-8 space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">
          Alternative Connections: {journey.connectingStation} → {journey.destination}
        </h1>
        <p className="mt-1 text-sm text-slate-300">
          Schedule-based alternatives ranked by earliest arrival and feasible transfer buffer.
          Seat availability is not verified; always confirm on official IRCTC/NTES.
        </p>
      </div>

      {alternatives.length === 0 ? (
        <div className="rounded-xl border border-slate-800 bg-[#102338] p-6 text-sm text-slate-300 space-y-3">
          <p>
            {journey.sourceMode === "MANUAL"
              ? `Verified alternative train schedules are not available for manual journeys (${journey.connectingStation} → ${journey.destination}). FogGuard never injects fictional trains into manual trips.`
              : `No feasible alternative train was found in the synthetic demo catalog for ${journey.connectingStation} → ${journey.destination} under the conservative arrival window.`}
          </p>
          <div className="flex flex-wrap gap-3">
            <a
              href="https://www.irctc.co.in/nget/train-search"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-lg border border-sky-500/50 bg-sky-950/60 px-3 py-1.5 text-xs font-semibold text-sky-200 hover:bg-sky-900"
            >
              <span>Search on IRCTC</span>
              <ExternalLink className="h-3.5 w-3.5" />
            </a>
            <a
              href="https://enquiry.indianrail.gov.in/"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-600 bg-[#081421] px-3 py-1.5 text-xs font-semibold text-slate-200 hover:border-sky-400"
            >
              <span>Check Official NTES</span>
              <ExternalLink className="h-3.5 w-3.5" />
            </a>
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          {alternatives.map((alt) => (
            <article
              key={alt.trainNumber}
              className="rounded-xl border border-slate-800 bg-[#102338] p-6 space-y-3"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-lg font-semibold text-white">
                  #{alt.trainNumber} — {alt.trainName}
                </h2>
                <span className="rounded-lg border border-emerald-500/50 bg-emerald-950/60 px-3 py-1 text-xs font-semibold text-emerald-300">
                  Transfer Buffer: {formatMinutes(alt.transferBufferMinutes)}
                </span>
              </div>
              <div className="grid gap-3 text-sm text-slate-200 sm:grid-cols-3">
                <div>
                  <span className="text-xs text-slate-400 block">Departure</span>
                  {formatIstTime(alt.departureUtc)}
                </div>
                <div>
                  <span className="text-xs text-slate-400 block">Arrival</span>
                  {formatIstTime(alt.arrivalUtc)}
                </div>
                <div>
                  <span className="text-xs text-slate-400 block">Duration</span>
                  {formatMinutes(alt.durationMinutes)}
                </div>
              </div>
              <p className="text-xs text-slate-300">{alt.recommendationReason}</p>
              <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                <SourceBadge meta={alt.sourceMetadata} />
                <a
                  href={alt.officialEnquiryUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 rounded-lg border border-sky-500/50 bg-sky-950/60 px-3 py-1.5 text-xs font-semibold text-sky-200 hover:bg-sky-900"
                >
                  <span>Verify on IRCTC</span>
                  <ExternalLink className="h-3.5 w-3.5" />
                </a>
              </div>
              <div className="text-xs font-medium text-amber-300">{alt.availabilityLabel}</div>
            </article>
          ))}
        </div>
      )}
    </main>
  );
}
