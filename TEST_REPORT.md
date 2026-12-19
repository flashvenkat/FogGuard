# Test Report — FogGuard (Production Verified)

**Execution Date:** 2026-12-19 IST  

## Summary

| Suite | Tool | Executed | Passed | Failed | Skipped | Notes |
|---|---|---|---|---|---|---|
| Backend Unit, Security, Packaging & Regression | `pytest` | 42 | 42 | 0 | 0 | Includes 13 Phase 3/DynamoDB regression tests (`3.65s`) |
| Frontend Typecheck & Production Build | `tsc -b && vite build` | 1 | 1 | 0 | 0 | Built `dist/` with `VITE_API_BASE_URL` (`2.10s`) |
| Frontend Component & UI Tests | `vitest` | 3 | 3 | 0 | 0 | Ran in `FogGuard/frontend` (`6.26s`) |
| Local Playwright E2E Browser Audit | `playwright` (Chromium) | 12 flows + 4 viewports | All passed | 0 | 0 | Local `127.0.0.1:8000` + `127.0.0.1:5173` |
| **Production Playwright E2E** (`https://fogguard.amplify.app`) | `playwright` (Chromium) | Hash deep links (`/#/planner`, `/#/methodology`, `/#/about`), `page.reload()` on `/#/dashboard/{id}`, 6 scenarios, monitoring, `403` isolation, mobile `390x844` | Passed (`api_calls=27`) | 0 | 0 | Live AWS API (`82p97ju36j.execute-api.ap-south-1.amazonaws.com`); zero console/network errors |
| Live AWS API Smoke Suite | `httpx` | 12 checks | 12 | 0 | 0 | Health (`dynamodb`), Scenarios A–F, `401`/`403` isolation, `LIVE` Open-Meteo, `MANUAL` (`alts=0`) |
