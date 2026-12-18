export function AboutPage() {
  return (
    <main className="mx-auto max-w-4xl px-4 py-8 space-y-6">
      <h1 className="text-2xl font-bold text-white">About FogGuard</h1>

      <section className="rounded-xl border border-slate-800 bg-[#102338] p-6 space-y-3 text-sm text-slate-300 leading-relaxed">
        <p>
          <strong>FogGuard</strong> is an uncertainty-aware winter railway journey assistant built
          for <strong>AWS Winter Hacks 2026</strong> (WeMakeDevs & AWS Builder Center) by{" "}
          <strong>Majjari Venkata Rushendra Sagar</strong> (B.Tech ECE, Class of 2027).
        </p>
        <p>
          Every winter, dense fog across northern India disrupts railway schedules and leaves
          passengers with connecting trains guessing whether they can still make their onward
          train. FogGuard turns fragmented schedule, delay, transfer, and visibility inputs into
          transparent, explainable connection intelligence.
        </p>
        <p className="rounded-lg border border-amber-500/40 bg-amber-950/40 p-3 text-xs text-amber-200">
          <strong>Disclaimer:</strong> FogGuard is an independent educational/hackathon project
          and is not affiliated with Indian Railways, IRCTC, or CRIS/NTES. It does not guarantee
          train arrival times, passenger safety, ticket availability, or successful connections.
        </p>
      </section>
    </main>
  );
}
