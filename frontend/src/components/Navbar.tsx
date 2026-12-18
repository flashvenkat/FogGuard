import { Eye, Globe } from "lucide-react";
import { Link, useLocation } from "react-router-dom";
import { Logo } from "./Logo";
import { TRANSLATIONS, type LangCode } from "../utils/i18n";

interface NavbarProps {
  lang: LangCode;
  setLang: (l: LangCode) => void;
  highContrast: boolean;
  setHighContrast: (v: boolean) => void;
  activeJourneyId: string | null;
}

export function Navbar({
  lang,
  setLang,
  highContrast,
  setHighContrast,
  activeJourneyId,
}: NavbarProps) {
  const t = TRANSLATIONS[lang];
  const loc = useLocation();

  const links = [
    { to: "/", label: t.navHome },
    { to: "/planner", label: t.navPlanner },
    {
      to: activeJourneyId ? `/dashboard/${activeJourneyId}` : "/dashboard",
      label: t.navDashboard,
    },
    { to: "/alternatives", label: t.navAlternatives },
    { to: "/monitoring", label: t.navMonitoring },
    { to: "/methodology", label: t.navMethodology },
    { to: "/about", label: t.navAbout },
  ];

  return (
    <header className="sticky top-0 z-30 border-b border-slate-800 bg-[#081421]/95 backdrop-blur">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3">
        <Link
          to="/"
          className="flex items-center gap-2.5 rounded-md focus:outline-none focus:ring-2 focus:ring-sky-400"
        >
          <Logo className="h-8 w-8" />
          <div>
            <span className="text-lg font-bold tracking-tight text-[#F2F7FB]">
              FogGuard
            </span>
            <span className="ml-2 hidden rounded bg-sky-950 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-sky-300 sm:inline">
              Winter Intel
            </span>
          </div>
        </Link>

        <nav aria-label="Primary navigation" className="flex flex-wrap items-center gap-1">
          {links.map((item) => {
            const active =
              item.to === "/"
                ? loc.pathname === "/"
                : loc.pathname.startsWith(item.to.split("/").slice(0, 2).join("/"));
            return (
              <Link
                key={item.to}
                to={item.to}
                className={`rounded-md px-2.5 py-1.5 text-sm font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-sky-400 ${
                  active
                    ? "bg-[#102338] text-[#72C7F4]"
                    : "text-slate-300 hover:bg-[#102338]/60 hover:text-white"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="flex items-center gap-2">
          <label className="flex items-center gap-1 text-xs text-slate-300">
            <Globe className="h-3.5 w-3.5 text-sky-400" aria-hidden="true" />
            <select
              aria-label="Interface language"
              value={lang}
              onChange={(e) => setLang(e.target.value as LangCode)}
              className="rounded border border-slate-700 bg-[#102338] px-2 py-1 text-xs text-slate-100 focus:outline-none focus:ring-2 focus:ring-sky-400"
            >
              <option value="en">EN</option>
              <option value="hi">हिन्दी</option>
              <option value="te">తెలుగు</option>
            </select>
          </label>

          <button
            type="button"
            onClick={() => setHighContrast(!highContrast)}
            aria-pressed={highContrast}
            className="inline-flex items-center gap-1 rounded border border-slate-700 bg-[#102338] px-2.5 py-1 text-xs font-medium text-slate-200 hover:border-sky-400 focus:outline-none focus:ring-2 focus:ring-sky-400"
            title="Toggle high-contrast mode"
          >
            <Eye className="h-3.5 w-3.5 text-sky-400" aria-hidden="true" />
            <span className="hidden sm:inline">Contrast</span>
          </button>
        </div>
      </div>
    </header>
  );
}
