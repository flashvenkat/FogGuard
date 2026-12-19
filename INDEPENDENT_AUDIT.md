# Independent Technical & Security Audit — FogGuard

**Audit Date:** 2026-12-19 IST  
**Baseline Commit:** `9c8aead` (`phase1-checkpoint-9c8aead`)  

## Summary of Findings

| ID | Severity | Area | Finding | Affected Files | Fix Status |
|---|---|---|---|---|---|
| AUD-01 | **HIGH** | Security / IDOR | Journey endpoints (`GET`, `PATCH`, `POST /assess`, `POST /monitoring`, `GET /alerts`) do not enforce session/owner authorization, allowing any caller with a `journeyId` to read or mutate another user's journey. | `backend/app/api/routes.py`, `frontend/src/services/api.ts` | Fixing in Phase 1/6 |
| AUD-02 | **HIGH** | Weather Parsing | `OpenMeteoWeatherProvider` reads `hourly.visibility[0]` (00:00 UTC) instead of aligning to the current hour timestamp. | `backend/app/providers/weather.py` | Fixing in Phase 2 |
| AUD-03 | **HIGH** | Cloud / DynamoDB | `DynamoDBRepository.list_monitored_journeys` performs a full table `Scan`, and `save_preferences` omits TTL (`expiresAt`). | `backend/app/repositories/storage.py`, `infrastructure/template.yaml` | Fixing in Phase 6/8 |
| AUD-04 | **MEDIUM** | AWS Packaging | `backend/requirements.txt` includes `pytest` (dev-only), inflating Lambda deployment packages. | `backend/requirements.txt` | Fixing in Phase 8 |
| AUD-05 | **MEDIUM** | Frontend State | Refreshing `/alternatives` or `/monitoring` loses `activeDetail` in React state because `activeJourneyId` is not persisted in `sessionStorage`. | `frontend/src/App.tsx` | Fixing in Phase 4 |
| AUD-06 | **MEDIUM** | Input Edge Case | `PlannerPage` sends `delayUpdatedAt = now` even when `reportedDelayMinutes` is blank (`null`); backend should also flag contradictory schedules (`onward < incoming scheduled`). | `frontend/src/pages/PlannerPage.tsx`, `backend/app/risk_engine/engine.py` | Fixing in Phase 3/4 |
| AUD-07 | **LOW** | i18n Scope | Hindi (`hi`) and Telugu (`te`) translations cover navigation and core labels, while dynamic risk explanations remain English. | `frontend/src/utils/i18n.ts` | Documented explicitly |

## Verified Accurate in Baseline (`9c8aead`)
- Nominal & conservative buffer formulas (`onward - arrival - transfer`) are mathematically sound in UTC.
- Risk (`LOW`/`MODERATE`/`HIGH`/`CRITICAL`/`UNKNOWN`) and Confidence (`HIGH`/`MEDIUM`/`LOW`/`INSUFFICIENT_DATA`) are genuinely independent.
- Missing `reportedDelayMinutes` returns `UNKNOWN` risk and `INSUFFICIENT_DATA` confidence.
- Midnight crossings (`23:40 IST` -> `00:55 IST`) compute accurate positive buffers.
- Alternative journeys carry explicit `"Schedule-based alternative — availability not verified"` labels.
- Alert deduplication (SHA-256) and cooldown logic work deterministically.
