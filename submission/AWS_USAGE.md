# AWS Usage & Architecture Rationale — FogGuard

> **Deployment Status:** Authored and structurally audited in `infrastructure/template.yaml` and `backend/app/lambda_handler.py`. Cloud provisioning (`sam deploy`) is pending AWS CLI/SAM CLI installation and user AWS credentials + cost approval.

| AWS Service | Role in FogGuard | Dependent Functionality |
|---|---|---|
| **Amazon API Gateway (HTTP API)** | Low-cost, low-latency HTTPS entrypoint with restricted CORS | Exposes `/api/v1/*` to the React SPA |
| **AWS Lambda (`FogGuardApiFunction`)** | Serverless Python 3.12 + FastAPI + Mangum compute | Journey creation, risk & fog assessment, alternatives, manual monitoring |
| **AWS Lambda (`FogGuardMonitoringFunction`)** | Scheduled serverless worker | Periodic reassessment of active monitored journeys |
| **Amazon EventBridge** | `rate(15 minutes)` scheduled rule | Triggers `FogGuardMonitoringFunction` automatically |
| **Amazon DynamoDB** | 4 `PAY_PER_REQUEST` tables (`Journeys`, `Assessments`, `Alerts`, `WeatherCache`) + `monitoring-index` GSI + TTL | Journey persistence, assessment history, deduplicated alerts, weather cache |
| **Amazon SNS** | Pub/Sub alerts topic (`fogguard-alerts-{env}`) | Optional confirmed email notifications on risk escalation |
| **Amazon CloudWatch Logs** | Centralized Lambda execution logs (14-day retention) | Operational observability without unbounded storage cost |
| **AWS Amplify Hosting (Target)** | Managed CI/CD + CDN for Vite/React SPA | Public HTTPS frontend hosting |
