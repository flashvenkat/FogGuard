# AWS SAM Infrastructure Audit — FogGuard

**Template Audited:** `infrastructure/template.yaml`  
**Audit Date:** 2026-12-19 IST  

## Verification Checklist
- **SAM Transform & Globals:** `AWS::Serverless-2016-10-31`, `python3.12`, `256 MB`, `15s` timeout (30s for monitoring).
- **Lambda Handlers & CodeUri:**
  - `FogGuardApiFunction`: `CodeUri: ../backend/`, `Handler: app.lambda_handler.api_handler` (verified present in `backend/app/lambda_handler.py`).
  - `FogGuardMonitoringFunction`: `CodeUri: ../backend/`, `Handler: app.lambda_handler.monitoring_handler` (verified present, invokes `refresh_all_monitored()`).
- **Dependencies:** `backend/requirements.txt` contains runtime-only packages (`fastapi`, `uvicorn`, `pydantic`, `httpx`, `boto3`, `mangum`); `pytest` moved to `backend/requirements-dev.txt`.
- **DynamoDB Keys, GSI & TTL:**
  - `JourneysTable`: PK `journeyId`, GSI `monitoring-index` (`monitoringEnabled`), TTL `expiresAt`.
  - `AssessmentsTable`: PK `journeyId`, SK `createdAt`.
  - `AlertsTable`: PK `journeyId`, SK `createdAt`.
  - `WeatherCacheTable`: PK `cacheKey`, TTL `expiresAt`.
- **IAM Least Privilege:** Scoped `DynamoDBCrudPolicy` per table and `SNSPublishMessagePolicy` on `AlertsTopic`.
- **CloudWatch Log Retention:** Explicit `14` days on both Lambda log groups.
- **CORS:** Restricted to `CorsAllowedOrigin` parameter, allowing `Content-Type`, `X-Request-Id`, `X-Session-Token`.
- **CLI Validation Status:** `sam validate --lint` and `sam build` were not executed locally because AWS SAM CLI is not installed on this machine.
