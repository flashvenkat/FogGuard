import type {
  AlertRecord,
  DemoScenarioSummary,
  JourneyCreateRequest,
  JourneyDetailResponse,
  StationInfo,
} from "../types/fogguard";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";

function getSessionToken(): string {
  const key = "fogguard_session_token";
  try {
    let tok = window.localStorage.getItem(key);
    if (!tok || tok.length < 16) {
      tok =
        typeof crypto !== "undefined" && "randomUUID" in crypto
          ? crypto.randomUUID()
          : `sess-${Math.random().toString(36).slice(2)}-${Date.now().toString(36)}`;
      window.localStorage.setItem(key, tok);
    }
    return tok;
  } catch {
    return `sess-mem-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      "X-Session-Token": getSessionToken(),
      ...(init?.headers ?? {}),
    },
    ...init,
  });
  if (!resp.ok) {
    let message = `Request failed (${resp.status})`;
    try {
      const errBody = await resp.json();
      if (errBody?.detail) {
        message = typeof errBody.detail === "string" ? errBody.detail : JSON.stringify(errBody.detail);
      }
    } catch {
      // ignore non-json error body
    }
    throw new Error(message);
  }
  return (await resp.json()) as T;
}

export const api = {
  getStations: () => request<StationInfo[]>("/stations"),
  getDemoScenarios: () => request<DemoScenarioSummary[]>("/demo/scenarios"),
  startDemoScenario: (scenarioId: string) =>
    request<JourneyDetailResponse>(`/demo/scenarios/${scenarioId}/start`, {
      method: "POST",
    }),
  advanceDemoScenario: (scenarioId: string, journeyId: string) =>
    request<JourneyDetailResponse>(
      `/demo/scenarios/${scenarioId}/advance?journeyId=${encodeURIComponent(journeyId)}`,
      { method: "POST" }
    ),
  createJourney: (payload: JourneyCreateRequest) =>
    request<JourneyDetailResponse>("/journeys", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getJourney: (journeyId: string) =>
    request<JourneyDetailResponse>(`/journeys/${journeyId}`),
  updateJourneyDelay: (journeyId: string, incomingDelayMinutes: number) =>
    request<JourneyDetailResponse>(`/journeys/${journeyId}`, {
      method: "PATCH",
      body: JSON.stringify({ incomingDelayMinutes }),
    }),
  toggleMonitoring: (
    journeyId: string,
    enabled: boolean,
    emailEnabled = false,
    emailAddress: string | null = null,
    cooldownMinutes = 30
  ) =>
    request<JourneyDetailResponse>(`/journeys/${journeyId}/monitoring`, {
      method: "POST",
      body: JSON.stringify({
        enabled,
        emailEnabled,
        emailAddress,
        cooldownMinutes,
      }),
    }),
  runMonitoringSweep: () =>
    request<AlertRecord[]>("/monitoring/run", { method: "POST" }),
};
