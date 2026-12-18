import type { SourceMetadata } from "../types/fogguard";

const TYPE_STYLE: Record<string, string> = {
  LIVE: "border-emerald-500/50 bg-emerald-950/60 text-emerald-300",
  CACHED: "border-sky-500/50 bg-sky-950/60 text-sky-300",
  MANUAL: "border-indigo-500/50 bg-indigo-950/60 text-indigo-200",
  DEMO: "border-amber-500/50 bg-amber-950/60 text-amber-300",
  UNAVAILABLE: "border-red-500/50 bg-red-950/60 text-red-300",
};

export function SourceBadge({ meta }: { meta: SourceMetadata }) {
  return (
    <div className="flex flex-wrap items-center gap-2 text-xs">
      <span
        className={`rounded border px-2 py-0.5 font-semibold ${
          TYPE_STYLE[meta.sourceType] ?? TYPE_STYLE.UNAVAILABLE
        }`}
      >
        {meta.sourceType}
      </span>
      <span className="text-slate-300">{meta.source}</span>
      <span className="text-slate-400">• Freshness: {meta.freshness}</span>
      {meta.ageMinutes !== null && (
        <span className="text-slate-400">({Math.round(meta.ageMinutes)}m old)</span>
      )}
    </div>
  );
}
