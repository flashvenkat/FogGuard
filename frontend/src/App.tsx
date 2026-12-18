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
import type { JourneyDetailResponse } from "./types/fogguard";
import type { LangCode } from "./utils/i18n";

export function App() {
  const [lang, setLang] = useState<LangCode>("en");
  const [highContrast, setHighContrast] = useState(false);
  const [activeDetail, setActiveDetail] = useState<JourneyDetailResponse | null>(null);

  useEffect(() => {
    document.documentElement.classList.toggle("high-contrast", highContrast);
  }, [highContrast]);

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
            element={<LandingPage lang={lang} onJourneyLoaded={setActiveDetail} />}
          />
          <Route
            path="/planner"
            element={<PlannerPage onJourneyLoaded={setActiveDetail} />}
          />
          <Route
            path="/dashboard"
            element={
              <DashboardPage
                lang={lang}
                activeDetail={activeDetail}
                onJourneyLoaded={setActiveDetail}
              />
            }
          />
          <Route
            path="/dashboard/:journeyId"
            element={
              <DashboardPage
                lang={lang}
                activeDetail={activeDetail}
                onJourneyLoaded={setActiveDetail}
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
                onJourneyLoaded={setActiveDetail}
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
