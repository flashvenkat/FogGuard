import { useEffect, useState } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Navbar } from "./components/Navbar";
import { LandingPage } from "./pages/LandingPage";
import { PlannerPage } from "./pages/PlannerPage";
import { DashboardPage } from "./pages/DashboardPage";
import { AlternativesPage } from "./pages/AlternativesPage";
import { MonitoringPage } from "./pages/MonitoringPage";
import { MethodologyPage } from "./pages/MethodologyPage";
import { AboutPage } from "./pages/AboutPage";
import { api } from "./services/api";
import type { JourneyDetailResponse } from "./types/fogguard";
import type { LangCode } from "./utils/i18n";

const ACTIVE_JOURNEY_KEY = "fogguard_active_journey_id";

export function App() {
  const [lang, setLang] = useState<LangCode>("en");
  const [highContrast, setHighContrast] = useState(false);
  const [activeDetail, setActiveDetail] = useState<JourneyDetailResponse | null>(null);

  const handleJourneyLoaded = (detail: JourneyDetailResponse) => {
    setActiveDetail(detail);
    try {
      window.sessionStorage.setItem(ACTIVE_JOURNEY_KEY, detail.journey.journeyId);
    } catch {
      // ignore storage failure
    }
  };

  useEffect(() => {
    document.documentElement.classList.toggle("high-contrast", highContrast);
  }, [highContrast]);

  useEffect(() => {
    if (activeDetail) return;
    try {
      const savedId = window.sessionStorage.getItem(ACTIVE_JOURNEY_KEY);
      if (savedId) {
        api.getJourney(savedId).then(setActiveDetail).catch(() => {
          window.sessionStorage.removeItem(ACTIVE_JOURNEY_KEY);
        });
      }
    } catch {
      // ignore storage failure
    }
  }, [activeDetail]);

  return (
    <BrowserRouter>
      <div className="min-h-screen bg-[#081421] text-[#F2F7FB]">
        <Navbar
          lang={lang}
          setLang={setLang}
          highContrast={highContrast}
          setHighContrast={setHighContrast}
          activeJourneyId={activeDetail?.journey.journeyId ?? null}
        />
        <Routes>
          <Route
            path="/"
            element={<LandingPage lang={lang} onJourneyLoaded={handleJourneyLoaded} />}
          />
          <Route
            path="/planner"
            element={<PlannerPage onJourneyLoaded={handleJourneyLoaded} />}
          />
          <Route
            path="/dashboard"
            element={
              <DashboardPage
                lang={lang}
                activeDetail={activeDetail}
                onJourneyLoaded={handleJourneyLoaded}
              />
            }
          />
          <Route
            path="/dashboard/:journeyId"
            element={
              <DashboardPage
                lang={lang}
                activeDetail={activeDetail}
                onJourneyLoaded={handleJourneyLoaded}
              />
            }
          />
          <Route
            path="/alternatives"
            element={<AlternativesPage activeDetail={activeDetail} />}
          />
          <Route
            path="/monitoring"
            element={
              <MonitoringPage
                activeDetail={activeDetail}
                onJourneyLoaded={handleJourneyLoaded}
              />
            }
          />
          <Route path="/methodology" element={<MethodologyPage />} />
          <Route path="/about" element={<AboutPage />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
}

export default App;
