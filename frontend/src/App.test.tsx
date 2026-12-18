import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";
import App from "./App";
import { ConfidenceBadge, RiskBadge } from "./components/RiskBadge";
import { SourceBadge } from "./components/SourceBadge";

describe("FogGuard Frontend", () => {
  it("renders landing page with tagline and action buttons", () => {
    render(<App />);
    expect(screen.getByText(/Navigate uncertainty\. Arrive with confidence\./i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Start Planning/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Try Demo Journey/i })).toBeInTheDocument();
  });

  it("renders RiskBadge and ConfidenceBadge distinctly for UNKNOWN and CRITICAL", () => {
    render(
      <div>
        <RiskBadge level="UNKNOWN" />
        <RiskBadge level="CRITICAL" />
        <ConfidenceBadge level="LOW" />
      </div>
    );
    expect(screen.getByText("UNKNOWN RISK")).toBeInTheDocument();
    expect(screen.getByText("CRITICAL RISK")).toBeInTheDocument();
    expect(screen.getByText("CONFIDENCE: LOW")).toBeInTheDocument();
  });

  it("renders SourceBadge with explicit sourceType and freshness", () => {
    render(
      <SourceBadge
        meta={{
          source: "Open-Meteo",
          sourceType: "LIVE",
          observedAt: "2026-12-20T00:00:00Z",
          retrievedAt: "2026-12-20T00:05:00Z",
          isSimulated: false,
          freshness: "RECENT",
          ageMinutes: 5,
          qualityNotes: [],
        }}
      />
    );
    expect(screen.getByText("LIVE")).toBeInTheDocument();
    expect(screen.getByText("Open-Meteo")).toBeInTheDocument();
    expect(screen.getByText(/Freshness: RECENT/i)).toBeInTheDocument();
  });
});
