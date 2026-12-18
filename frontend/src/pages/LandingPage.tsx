import {
  ArrowRight,
  BellRing,
  CloudFog,
  Compass,
  ShieldCheck,
  Train,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../services/api";
import { TRANSLATIONS, type LangCode } from "../utils/i18n";
import type { JourneyDetailResponse } from "../types/fogguard";
import { useState } from "react";

interface LandingPageProps {
  lang: LangCode;
  onJourneyLoaded: (detail: JourneyDetailResponse) => void;
}

export function LandingPage({ lang, onJourneyLoaded }: LandingPageProps) {
  const t = TRANSLATIONS[lang];
  const navigate = useNavigate();
  const [loadingDemo, setLoadingDemo] = useState(false);

  async function handleQuickDemo() {
    setLoadingDemo(true);
    try {
      const detail = await api.startDemoScenario("scenario-b-tight");
      onJourneyLoaded(detail);
      navigate(`/dashboard/${detail.journey.journeyId}`);
    } finally {
      setLoadingDemo(false);
    }
  }

  return (
    <main className="mx-auto max-w-7xl px-4 py-10 space-y-12">
      <section className="rounded-2xl border border-slate-800 bg-[#102338] p-8 md:p-12">
        <div className="max-w-3xl space-y-5">
          <div className="inline-flex items-center gap-2 rounded-full border border-sky-500/40 bg-sky-950/60 px-3 py-1 text-xs font-semibold text-sky-300">
            <CloudFog className="h-3.5 w-3.5" aria-hidden="true" />
            <span>AWS Winter Hacks 2026 • Winter Railway Intelligence</span>
          </div>

          <h1 className="text-3xl font-bold tracking-tight text-[#F2F7FB] sm:text-5xl">
            {t.tagline}
          </h1>

          <p className="text-base leading-relaxed text-slate-300 sm:text-lg">
            FogGuard helps Indian railway passengers travelling through winter fog evaluate
            connecting train risk, separate data freshness from delay severity, and discover
            schedule-based alternatives before arriving at the junction.
          </p>

          <div className="flex flex-wrap gap-3 pt-2">
            <Link
              to="/planner"
              className="inline-flex items-center gap-2 rounded-lg bg-[#72C7F4] px-5 py-3 text-sm font-semibold text-[#081421] hover:bg-sky-300 focus:outline-none focus:ring-2 focus:ring-sky-400"
            >
              <span>{t.startPlanning}</span>
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>

            <button
              type="button"
              onClick={handleQuickDemo}
              disabled={loadingDemo}
              className="inline-flex items-center gap-2 rounded-lg border border-slate-600 bg-[#081421] px-5 py-3 text-sm font-semibold text-slate-100 hover:border-sky-400 focus:outline-none focus:ring-2 focus:ring-sky-400 disabled:opacity-60"
            >
              <Train className="h-4 w-4 text-sky-400" aria-hidden="true" />
              <span>{loadingDemo ? "Loading Demo..." : t.tryDemo}</span>
            </button>
          </div>
        </div>
      </section>

      <section className="grid gap-5 md:grid-cols-3">
        <div className="rounded-xl border border-slate-800 bg-[#102338] p-6 space-y-2">
          <ShieldCheck className="h-6 w-6 text-emerald-400" aria-hidden="true" />
          <h2 className="text-lg font-semibold text-white">Risk vs. Confidence</h2>
          <p className="text-sm text-slate-300">
            Computes nominal and conservative transfer buffers in UTC/IST, while tracking railway
            update age so stale data never masquerades as certainty.
          </p>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#102338] p-6 space-y-2">
          <Compass className="h-6 w-6 text-sky-400" aria-hidden="true" />
          <h2 className="text-lg font-semibold text-white">Fog & Visibility Context</h2>
          <p className="text-sm text-slate-300">
            Integrates live Open-Meteo visibility and WMO fog codes as contextual uncertainty
            signals — never fabricating train delays from weather alone.
          </p>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#102338] p-6 space-y-2">
          <BellRing className="h-6 w-6 text-amber-400" aria-hidden="true" />
          <h2 className="text-lg font-semibold text-white">AWS Serverless Monitoring</h2>
          <p className="text-sm text-slate-300">
            Architected for Amazon API Gateway, AWS Lambda, DynamoDB, EventBridge Scheduler, and
            SNS with deduplicated risk-transition alerts.
          </p>
        </div>
      </section>

      <footer className="rounded-xl border border-slate-800/80 bg-[#081421] p-4 text-xs text-slate-400">
        {t.disclaimer}
      </footer>
    </main>
  );
}
