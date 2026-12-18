# Test Report — FogGuard

**Execution Date:** 2026-12-19 IST  

## Summary

| Suite | Tool | Executed | Passed | Failed | Skipped | Notes |
|---|---|---|---|---|---|---|
| Backend Unit & API Integration | `pytest` | 14 | 14 | 0 | 0 | Ran in `FogGuard/backend` (0.74s) |
| Frontend Typecheck & Production Build | `tsc -b && vite build` | 1 | 1 | 0 | 0 | Built `dist/` in 2.08s |
| Frontend Component & UI Tests | `vitest` | 3 | 3 | 0 | 0 | Ran in `FogGuard/frontend` (3.20s) |
| Live FastAPI Smoke Test | `uvicorn` + `Invoke-RestMethod` | 3 endpoints | 3 | 0 | 0 | Verified `/health`, `/demo/scenarios`, `/demo/scenarios/scenario-b-tight/start` |

## Covered Scenarios
- Positive buffer (`LOW` risk, `HIGH` confidence)
- Negative buffer (`CRITICAL` risk)
- Midnight crossing UTC/IST (`23:40 IST` → `00:55 IST` next day)
- Missing incoming delay (`UNKNOWN` risk, `INSUFFICIENT_DATA` confidence)
- Stale railway update (`LOW` confidence, explicit stale warning)
- Weather provider failure (`UNAVAILABLE` weather, core railway assessment preserved)
- Onward train delay & mobility extra time
- Deterministic alternative ranking & `"availability not verified"` label
- Alert deduplication & cooldown
- Invalid input rejection (`422`)
- Frontend landing, risk/confidence badges, and source metadata badge
