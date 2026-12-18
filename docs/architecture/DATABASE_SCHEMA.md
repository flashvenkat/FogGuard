# Database Schema — FogGuard (DynamoDB)

Defined in `infrastructure/template.yaml` using `PAY_PER_REQUEST` (on-demand) billing:

1. **`FogGuard-Journeys-{env}`**
   - Partition Key: `journeyId` (String)
   - TTL Attribute: `expiresAt` (Epoch seconds, 3-day default retention for demo/temporary journeys)
   - Stores journey configuration, `monitoringEnabled` flag, and latest assessment snapshot.

2. **`FogGuard-Assessments-{env}`**
   - Partition Key: `journeyId` (String), Sort Key: `createdAt` (ISO-8601 UTC String)
   - Stores immutable historical risk assessment snapshots for auditability and trend inspection.

3. **`FogGuard-Alerts-{env}`**
   - Partition Key: `journeyId` (String), Sort Key: `createdAt` (ISO-8601 UTC String)
   - Stores `alertId`, `eventType`, `previousRisk`, `currentRisk`, `deduplicationKey`, and `deliveryStatus`.

4. **`FogGuard-WeatherCache-{env}`**
   - Partition Key: `cacheKey` (String)
   - TTL Attribute: `expiresAt` (15-minute cache window for Open-Meteo responses).
