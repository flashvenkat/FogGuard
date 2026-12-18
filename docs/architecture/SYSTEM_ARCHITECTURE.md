# System Architecture — FogGuard

## 1. Overall System Architecture

> **Deployment Status Note:** Local FastAPI + React/Vite application is implemented and verified. AWS SAM infrastructure (`infrastructure/template.yaml`) is authored and ready for provisioning once AWS CLI/SAM CLI and credentials are configured.

```mermaid
flowchart LR
  User["Passenger Browser (React + Vite + Tailwind)"] -->|"HTTPS /api/v1"| APIGW["Amazon API Gateway HTTP API (Planned/SAM)"]
  User -->|"Local Dev Proxy"| FastAPI["FastAPI Application (Verified Local)"]
  APIGW --> LambdaAPI["AWS Lambda: FogGuardApiFunction (Mangum)"]
  LambdaAPI --> FastAPI
  FastAPI --> RiskEngine["Connection Risk & Fog Engine"]
  FastAPI --> Providers["Railway (Demo/Manual) & Open-Meteo Weather"]
  FastAPI --> Repo["Storage Repository (Memory / DynamoDB)"]
  EB["Amazon EventBridge (15-min Schedule)"] --> LambdaMon["AWS Lambda: FogGuardMonitoringFunction"]
  LambdaMon --> Repo
  LambdaMon --> SNS["Amazon SNS Alerts Topic"]
  SNS --> Email["Confirmed Email Subscribers"]
  LambdaAPI --> CW["Amazon CloudWatch Logs (14-day retention)"]
```

## 2. Passenger User Journey

```mermaid
flowchart TD
  A["Open FogGuard Landing Page"] --> B["Select Demo Scenario or Manual Entry"]
  B --> C["Submit Origin, Junction, Destination & Train Timings"]
  C --> D["Fetch Station Weather (Open-Meteo / Fixture)"]
  D --> E["Compute Nominal & Conservative Buffers (UTC/IST)"]
  E --> F["Display Risk Level + Independent Confidence"]
  F --> G["Review Explainable Factors & Transfer Timeline"]
  G --> H["Simulate Delay / Enable Monitoring"]
  H --> I["Receive Deduplicated Alerts & Alternative Trains"]
```

## 3. Connection Risk Calculation Flow

```mermaid
flowchart TD
  In["Incoming Arrival + Reported Delay + Update Age"] --> Miss{"Delay Missing?"}
  Miss -- Yes --> Unk["Risk: UNKNOWN | Confidence: INSUFFICIENT_DATA"]
  Miss -- No --> Buf["Compute Nominal & Conservative Buffers"]
  Fog["Open-Meteo Visibility / WMO Code"] --> Unc["Compute Arrival Uncertainty Window"]
  Unc --> Buf
  Buf --> Class{"Buffer Thresholds"}
  Class -- "Nominal < 0" --> Crit["CRITICAL"]
  Class -- "Nominal < 15 or Conservative < 0" --> High["HIGH"]
  Class -- "Nominal < 35 or Conservative < 15" --> Mod["MODERATE"]
  Class -- "Nominal >= 35" --> Low["LOW"]
  In --> Fresh{"Update Age"}
  Fresh -- "<= 10m" --> CHigh["Confidence: HIGH"]
  Fresh -- "10-30m" --> CMed["Confidence: MEDIUM"]
  Fresh -- "> 30m or Unknown" --> CLow["Confidence: LOW"]
```

## 4. AWS Monitoring & Notification Flow

```mermaid
sequenceDiagram
  participant EB as EventBridge (15m)
  participant Mon as Monitoring Lambda
  participant DDB as DynamoDB (Journeys/Assessments/Alerts)
  participant SNS as Amazon SNS
  EB->>Mon: Trigger Scheduled Sweep
  Mon->>DDB: Scan Active Monitored Journeys
  Mon->>Mon: Reassess Risk & Check Cooldown/Dedup
  Mon->>DDB: Persist New Assessment & Alert
  Mon->>SNS: Publish Alert (if Email Enabled)
```

## 5. Data Provider & Freshness Architecture

```mermaid
flowchart LR
  Req["Assessment Request"] --> Rail["RailwayProvider ABC"]
  Rail --> Demo["DemoRailwayProvider (DEMO)"]
  Rail --> Manual["ManualRailwayProvider (MANUAL)"]
  Req --> Wx["WeatherProvider ABC"]
  Wx --> OM["OpenMeteoWeatherProvider (LIVE / CACHED / UNAVAILABLE)"]
```

## 6. Database Entity Relationships

```mermaid
erDiagram
  JOURNEYS ||--o{ RISK_ASSESSMENTS : has
  JOURNEYS ||--o{ ALERTS : generates
  JOURNEYS {
    string journeyId PK
    string ownerId
    string monitoringEnabled
    number expiresAt
    string payload
  }
  RISK_ASSESSMENTS {
    string journeyId PK
    string createdAt SK
    string assessmentId
    string payload
  }
  ALERTS {
    string journeyId PK
    string createdAt SK
    string alertId
    string deduplicationKey
  }
  WEATHER_CACHE {
    string cacheKey PK
    number expiresAt
    string payload
  }
```
