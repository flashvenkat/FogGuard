import type { RiskAssessment } from "../types/fogguard";
import { formatIstTime, formatMinutes } from "../utils/time";

export function TransferTimeline({ assessment }: { assessment: RiskAssessment }) {
  const milestones = [
    {
      label: "Scheduled Arrival",
      time: formatIstTime(assessment.scheduledArrivalUtc),
      tone: "bg-slate-400",
    },
    {
      label: "Reported / Effective Arrival",
      time: assessment.effectiveArrivalUtc
        ? formatIstTime(assessment.effectiveArrivalUtc)
        : "Unavailable (delay missing)",
      tone: assessment.effectiveArrivalUtc ? "bg-sky-400" : "bg-slate-500",
    },
    {
      label: "Latest Plausible Arrival",
      time: assessment.latestPlausibleArrivalUtc
        ? formatIstTime(assessment.latestPlausibleArrivalUtc)
        : "Unavailable",
      tone: assessment.latestPlausibleArrivalUtc ? "bg-amber-400" : "bg-slate-500",
    },
    {
      label: `Transfer Required (${assessment.requiredTransferMinutes}m)`,
      time:
        assessment.nominalBufferMinutes !== null
          ? `Nominal buffer: ${formatMinutes(assessment.nominalBufferMinutes)}`
          : "Nominal buffer: Unavailable",
      tone:
        assessment.nominalBufferMinutes === null
          ? "bg-slate-500"
          : assessment.nominalBufferMinutes < 0
          ? "bg-red-500"
          : assessment.nominalBufferMinutes < 15
          ? "bg-amber-500"
          : "bg-emerald-500",
    },
    {
      label: "Onward Departure",
      time: formatIstTime(assessment.effectiveOnwardDepartureUtc),
      tone: "bg-emerald-400",
    },
  ];

  return (
    <div className="rounded-xl border border-slate-800 bg-[#102338] p-5">
      <div className="mb-4 flex items-center justify-between">
        <h3 className="text-sm font-semibold uppercase tracking-wider text-sky-300">
          Connection Transfer Timeline
        </h3>
        <span className="text-xs text-slate-400">All times displayed in IST</span>
      </div>
      <ol className="relative space-y-4 border-l border-slate-700 pl-5">
        {milestones.map((m) => (
          <li key={m.label} className="relative">
            <span
              className={`absolute -left-[25px] top-1.5 h-3 w-3 rounded-full border-2 border-[#081421] ${m.tone}`}
              aria-hidden="true"
            />
            <div className="flex flex-col justify-between gap-1 sm:flex-row sm:items-center">
              <span className="text-sm font-medium text-slate-100">{m.label}</span>
              <span className="font-mono text-xs text-slate-300">{m.time}</span>
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}
