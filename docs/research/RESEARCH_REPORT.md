# Research Report — Winter Railway Fog & Connecting Journey Risk

## 1. Problem Validation
During peak winter months (December–February) across Northern and Central India, dense radiation fog frequently reduces visibility below safe operating thresholds. According to Indian Railways operational practices and PIB/media reports:
- Loco pilots must operate at restricted speeds using fog safety devices (such as *Fog PASS*).
- Late-arriving incoming rakes cause cascading delays across connected routes, and heavily delayed trains (often 6+ hours) may be officially rescheduled or diverted.
- Indian Railways **does not** provide an automatic "Connecting Train Guarantee" for passengers holding separate PNRs. If Train A is delayed by fog, Train B departs on schedule unless independently delayed.

## 2. Core Passenger Gap
Existing apps report raw train status (e.g., "Train A is 45 mins late"), forcing passengers to mentally calculate:
1. Whether `Scheduled Arrival + Reported Delay + Station Transfer Time` still leaves a safe margin before Train B's departure.
2. How old/stale the reported delay is (if the last update was 40 minutes ago, the actual delay may have worsened).
3. Whether local station visibility (dense fog) increases uncertainty.
4. What realistic alternative trains exist if the connection is likely to be missed.

## 3. FogGuard's Engineering Approach
FogGuard converts fragmented schedule, delay, transfer, and weather visibility signals into:
- **Deterministic Transfer Buffer Analysis:** Nominal buffer vs. Conservative buffer (accounting for arrival uncertainty).
- **Separate Risk & Confidence Classifications:** Preventing false reassurance when data is stale or missing.
- **Explicit Source Transparency:** Every data point is tagged `LIVE`, `CACHED`, `MANUAL`, `DEMO`, or `UNAVAILABLE` with timestamps.
- **AWS Serverless Monitoring:** EventBridge + Lambda + DynamoDB + SNS architecture for automated reassessment and alerting.
