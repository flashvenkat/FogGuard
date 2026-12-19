# AWS Usage & Architecture Rationale — FogGuard

> **Deployment Status:** Authored and structurally audited in `infrastructure/template.yaml` and `backend/app/lambda_handler.py`. Cloud provisioning (`sam deploy`) is pending AWS CLI/SAM CLI installation and user AWS credentials + cost approval.

| AWS Service | Role in FogGuard | Dependent Functionality |
|---|---|---|
| **Amazon API Gateway (HTTP API)** | Low-cost, low-latency HTTPS entrypoint with restricted CORS & `DefaultRouteSettings` throttling (50 burst / 25 req/s) | Exposes `/api/v1/*` to the React SPA |
| **AWS Lambda (`FogGuardApiFunction`)** | Serverless Python 3.12 + FastAPI + Mangum compute | Journey creation, risk & fog assessment, alternatives, session-scoped monitoring |
| **AWS Lambda (`FogGuardMonitoringFunction`)** | Scheduled serverless worker | Bounded (limit 25) reassessment of active non-expired monitored journeys |
| **Amazon EventBridge** | `rate(15 minutes)` scheduled rule | Triggers `FogGuardMonitoringFunction` automatically |
| **Amazon DynamoDB** | 3 `PAY_PER_REQUEST` tables (`Journeys`, `Assessments`, `Alerts`) + `monitoring-index` GSI + TTL on all 3 tables | Journey persistence, assessment history (7d TTL), deduplicated alerts (7d TTL) |
| **Amazon SNS** | Pub/Sub alerts topic (`fogguard-alerts-{env}`) | Restricted to admin-controlled test subscription (`ALLOW_ADMIN_TEST_SNS=false` by default; public email disabled) |
| **Amazon CloudWatch Logs** | Centralized Lambda execution logs (14-day retention) | Operational observability without unbounded storage cost |
| **AWS Amplify Hosting (Target)** | Managed CI/CD + CDN for Vite/React SPA | Public HTTPS frontend hosting |
