# Database Schema — FogGuard (DynamoDB)

Defined in `infrastructure/template.yaml` using `PAY_PER_REQUEST` (on-demand) billing:

1. **`FogGuard-Journeys-{env}`**
   - Partition Key: `journeyId` (String)
   - GSI: `monitoring-index` (Partition Key: `monitoringEnabled`)
   - TTL Attribute: `expiresAt` (3-day default retention for temporary journeys & preferences)
   - Stores journey configuration, hashed `ownerHash`, `monitoringEnabled`, `demoStepIndex`, and latest assessment snapshot.

2. **`FogGuard-Assessments-{env}`**
   - Partition Key: `journeyId` (String), Sort Key: `createdAt` (ISO-8601 UTC String)
   - TTL Attribute: `expiresAt` (7-day retention)

3. **`FogGuard-Alerts-{env}`**
   - Partition Key: `journeyId` (String), Sort Key: `createdAt` (ISO-8601 UTC String)
   - TTL Attribute: `expiresAt` (7-day retention)

*(Note: The previously planned `WeatherCache` DynamoDB table was removed as unused; weather caching uses in-memory per-container TTL with dynamic freshness recalculation.)*
