export function MethodologyPage() {
  return (
    <main className="mx-auto max-w-5xl px-4 py-8 space-y-6">
      <h1 className="text-2xl font-bold text-white">Data Transparency & Risk Methodology</h1>

      <section className="rounded-xl border border-slate-800 bg-[#102338] p-6 space-y-3">
        <h2 className="text-lg font-semibold text-sky-300">1. Risk vs. Confidence Separation</h2>
        <p className="text-sm text-slate-300 leading-relaxed">
          FogGuard separates <strong>Connection Risk</strong> (LOW, MODERATE, HIGH, CRITICAL,
          UNKNOWN) from <strong>Assessment Confidence</strong> (HIGH, MEDIUM, LOW,
          INSUFFICIENT_DATA). A connection with a 40-minute nominal buffer whose railway update is 50
          minutes old is still flagged with LOW confidence so passengers are never given false
          reassurance.
        </p>
      </section>

      <section className="rounded-xl border border-slate-800 bg-[#102338] p-6 space-y-3">
        <h2 className="text-lg font-semibold text-sky-300">2. Buffer Formulas (UTC Canonical)</h2>
        <pre className="overflow-x-auto rounded-lg bg-[#081421] p-4 text-xs text-sky-200">
{`Effective Arrival    = Scheduled Arrival + Reported Delay
Required Transfer    = Station Baseline + Mobility Extra + Platform Uncertainty
Nominal Buffer       = Effective Onward Departure - Effective Arrival - Required Transfer
Conservative Buffer  = Effective Onward Departure - Latest Plausible Arrival - Required Transfer`}
        </pre>
      </section>

      <section className="rounded-xl border border-slate-800 bg-[#102338] p-6 space-y-3">
        <h2 className="text-lg font-semibold text-sky-300">3. Data Sources & Attribution</h2>
        <ul className="list-disc pl-5 text-sm text-slate-300 space-y-2">
          <li>
            <strong>Weather & Visibility:</strong> Live hourly visibility and WMO weather codes
            provided by{" "}
            <a
              href="https://open-meteo.com/"
              target="_blank"
              rel="noreferrer"
              className="text-sky-300 underline"
            >
              Open-Meteo.com
            </a>{" "}
            under CC-BY 4.0. Weather visibility is used strictly as contextual uncertainty, never
            fabricated into exact train delays.
          </li>
          <li>
            <strong>Railway Schedules & Delays:</strong> Indian Railways (NTES/CRIS) does not offer
            a free open public REST API. FogGuard uses explicit <code>DEMO</code> synthetic
            scenarios and passenger <code>MANUAL</code> entry, never scraping protected portals.
          </li>
          <li>
            <strong>Multilingual Scope:</strong> English is complete. Hindi (हिन्दी) and Telugu
            (తెలుగు) currently translate primary navigation and core risk/buffer labels; detailed
            dynamic risk explanations remain in English.
          </li>
        </ul>
      </section>
    </main>
  );
}
