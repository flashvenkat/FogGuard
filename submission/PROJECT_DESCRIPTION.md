# FogGuard — Project Descriptions & Submission Fields

## 50-Word Description
FogGuard is an uncertainty-aware winter railway connection assistant built on AWS. It combines train schedules, reported delays, transfer requirements, and Open-Meteo visibility data to compute nominal and conservative transfer buffers, separate risk from data confidence, and recommend schedule-based alternatives with proactive EventBridge and SNS alerts.

## 100-Word Description
Every winter, dense fog across northern India disrupts railway schedules and leaves passengers with connecting trains guessing whether their onward train is still reachable. FogGuard transforms fragmented schedule, delay, transfer, and weather visibility data into transparent, actionable journey intelligence. Built with React, TypeScript, FastAPI, and an AWS serverless architecture (API Gateway, Lambda, DynamoDB, EventBridge, SNS), FogGuard computes nominal and conservative transfer buffers, separates connection risk from data freshness confidence, highlights stale updates honestly, and recommends schedule-based alternative trains without fabricating live railway availability.

## 250-Word Description
During peak winter months in India, radiation fog forces trains to run at restricted speeds, creating cascading delays across major junctions like New Delhi, Kanpur Central, Lucknow, Prayagraj, and Varanasi. While existing apps show raw train status, passengers holding separate connecting tickets must still mentally calculate whether their transfer remains feasible—especially when railway updates are stale or station visibility is poor.

FogGuard is an uncertainty-aware winter railway journey assistant designed for AWS Winter Hacks 2026. Rather than presenting a single misleading certainty, FogGuard's deterministic risk engine computes both nominal and conservative transfer buffers in canonical UTC/IST, accounts for mobility and station transfer requirements, and integrates live Open-Meteo visibility and WMO fog codes as contextual uncertainty signals. Crucially, FogGuard separates **Connection Risk** (`LOW`, `MODERATE`, `HIGH`, `CRITICAL`, `UNKNOWN`) from **Assessment Confidence** (`HIGH`, `MEDIUM`, `LOW`, `INSUFFICIENT_DATA`), ensuring stale or missing data never masquerades as a safe connection.

Every data point is tagged with explicit source metadata (`LIVE`, `CACHED`, `MANUAL`, `DEMO`, `UNAVAILABLE`) and timestamps. When a connection becomes tight or critical, FogGuard ranks schedule-based alternative trains (clearly labelled as availability-unverified with direct IRCTC/NTES links) and supports an AWS serverless monitoring pipeline using Amazon API Gateway, AWS Lambda (Python + Mangum), DynamoDB with TTL, EventBridge 15-minute scheduled sweeps, and Amazon SNS alerts.

## 500-Word Description
Winter fog across northern and central India turns routine rail connections into high-stress decisions for students, families, and elderly passengers. Indian Railways does not guarantee onward connections across separate tickets, and official live running APIs (NTES/CRIS) are not openly available for independent student applications. As a result, passengers either miss connections without warning or abandon viable journeys due to confusing, fragmented information.

**FogGuard** ("Navigate uncertainty. Arrive with confidence.") addresses this gap with a transparent, uncertainty-aware connection intelligence platform built for **AWS Winter Hacks 2026**.

### Key Engineering Innovations
1. **Deterministic Connection Risk Engine (`backend/app/risk_engine/engine.py`):**
   - Performs all time arithmetic in timezone-aware UTC and displays IST (`Asia/Kolkata`), correctly handling midnight crossings and multi-day journeys.
   - Computes both **Nominal Transfer Buffer** (`onward_departure - effective_arrival - required_transfer`) and **Conservative Transfer Buffer** (`onward_departure - latest_plausible_arrival - required_transfer`).
   - Supports configurable station transfer baselines plus passenger mobility buffers without requiring disclosure of medical conditions.
2. **Independent Risk vs. Confidence Model:**
   - Separates **Risk Level** (`LOW`, `MODERATE`, `HIGH`, `CRITICAL`, `UNKNOWN`) from **Confidence Level** (`HIGH`, `MEDIUM`, `LOW`, `INSUFFICIENT_DATA`).
   - Classifies railway update freshness (`RECENT <= 10m`, `AGING 10–30m`, `STALE > 30m`, `UNKNOWN`) so outdated telemetry automatically widens arrival uncertainty and lowers confidence.
3. **Contextual Fog Intelligence (`backend/app/risk_engine/fog.py`):**
   - Queries Open-Meteo (`CC-BY 4.0`) for station visibility (meters) and WMO fog codes (`45`, `48`).
   - Uses weather strictly as a contextual uncertainty factor rather than fabricating exact train delay predictions, and degrades gracefully to `UNAVAILABLE` if the weather API fails.
4. **Ethical Data Provider Abstraction:**
   - Implements `DemoRailwayProvider` (6 deterministic synthetic scenarios A–F) and `ManualRailwayProvider` (passenger-entered timings and NTES delays), avoiding unauthorized scraping while remaining ready for licensed B2B feeds.
5. **AWS Serverless Architecture (`infrastructure/template.yaml`):**
   - **Amazon API Gateway HTTP API** + **AWS Lambda** (Python 3.12 + FastAPI + Mangum)
   - **Amazon DynamoDB** (`PAY_PER_REQUEST` with TTL on Journeys & WeatherCache, plus Assessments and Alerts tables)
   - **Amazon EventBridge** (15-minute scheduled monitoring rule)
   - **Amazon SNS** (deduplicated, cooldown-protected alerts with confirmed email subscriptions)
   - **Amazon CloudWatch** (14-day log retention)

## Likely Submission Form Fields
- **Project Name:** FogGuard
- **Tagline:** Navigate uncertainty. Arrive with confidence.
- **Category:** TravelTech / Cloud Computing / Winter Safety
- **AWS Services Used:** AWS Lambda, Amazon API Gateway (HTTP API), Amazon DynamoDB, Amazon EventBridge, Amazon SNS, Amazon CloudWatch, AWS SAM, AWS Amplify Hosting (target)
- **GitHub URL:** `https://github.com/flashvenkat/FogGuard`
- **Live Demo URL:** `https://fogguard.amplify.app`
- **AWS API URL:** `https://82p97ju36j.execute-api.ap-south-1.amazonaws.com`
