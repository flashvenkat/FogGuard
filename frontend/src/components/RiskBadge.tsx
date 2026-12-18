import {
  AlertOctagon,
  AlertTriangle,
  CheckCircle2,
  HelpCircle,
  ShieldAlert,
} from "lucide-react";
import type { ConfidenceLevel, RiskLevel } from "../types/fogguard";

const RISK_STYLES: Record<
  RiskLevel,
  { bg: string; border: string; text: string; label: string }
> = {
  LOW: {
    bg: "bg-emerald-950/70",
    border: "border-emerald-500/60",
    text: "text-emerald-300",
    label: "LOW RISK",
  },
  MODERATE: {
    bg: "bg-amber-950/70",
    border: "border-amber-500/60",
    text: "text-amber-300",
    label: "MODERATE RISK",
  },
  HIGH: {
    bg: "bg-orange-950/80",
    border: "border-orange-500/70",
    text: "text-orange-300",
    label: "HIGH RISK",
  },
  CRITICAL: {
    bg: "bg-red-950/80",
    border: "border-red-500/80",
    text: "text-red-300",
    label: "CRITICAL RISK",
  },
  UNKNOWN: {
    bg: "bg-slate-900",
    border: "border-slate-500/70",
    text: "text-slate-300",
    label: "UNKNOWN RISK",
  },
};

export function RiskBadge({ level }: { level: RiskLevel }) {
  const s = RISK_STYLES[level];
  const Icon =
    level === "LOW"
      ? CheckCircle2
      : level === "MODERATE"
      ? AlertTriangle
      : level === "HIGH"
      ? ShieldAlert
      : level === "CRITICAL"
      ? AlertOctagon
      : HelpCircle;

  return (
    <span
      className={`inline-flex items-center gap-2 rounded-lg border px-3 py-1.5 text-sm font-semibold ${s.bg} ${s.border} ${s.text}`}
      role="status"
      aria-label={`Connection risk: ${s.label}`}
    >
      <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
      <span>{s.label}</span>
    </span>
  );
}

const CONF_STYLES: Record<ConfidenceLevel, string> = {
  HIGH: "border-sky-500/60 bg-sky-950/60 text-sky-200",
  MEDIUM: "border-amber-500/60 bg-amber-950/60 text-amber-200",
  LOW: "border-red-500/60 bg-red-950/60 text-red-200",
  INSUFFICIENT_DATA: "border-slate-500/60 bg-slate-900 text-slate-300",
};

export function ConfidenceBadge({ level }: { level: ConfidenceLevel }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold tracking-wide ${CONF_STYLES[level]}`}
      aria-label={`Assessment confidence: ${level}`}
    >
      <span>CONFIDENCE: {level.replace("_", " ")}</span>
    </span>
  );
}
