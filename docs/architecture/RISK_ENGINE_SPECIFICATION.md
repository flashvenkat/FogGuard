# Risk Engine Specification — FogGuard (v1.0.0)

## 1. Canonical Time Representation
- All internal calculations use timezone-aware UTC `datetime` objects.
- Naive datetimes are normalized assuming `Asia/Kolkata` (IST, UTC+05:30) and converted to UTC.
- Midnight crossings and multi-day journeys are handled natively via UTC datetime arithmetic.

## 2. Core Buffer Formulas
- `effective_arrival = scheduled_arrival + incoming_reported_delay`
- `effective_onward_departure = onward_scheduled_departure + onward_reported_delay`
- `required_transfer = station_baseline_transfer + mobility_extra_minutes + platform_uncertainty_minutes`
- `nominal_buffer = (effective_onward_departure - effective_arrival) - required_transfer`
- `conservative_buffer = (effective_onward_departure - latest_plausible_arrival) - required_transfer`

## 3. Arrival Uncertainty Window
- Base late margin by railway freshness: `RECENT (<=10m) = 10m`, `AGING (10-30m) = 20m`, `STALE (>30m) = 30m + min(30, (age - 30) * 0.5)`, `UNKNOWN = 40m`.
- Fog visibility additive margin: `VERY_POOR (<200m) = +15m`, `POOR (200-999m) = +10m`, `REDUCED (1000-1999m) = +5m`, `GOOD/UNAVAILABLE = +0m`.

## 4. Risk vs. Confidence Classification
- **Risk Levels:**
  - `UNKNOWN`: Incoming delay is `None` (missing).
  - `CRITICAL`: `nominal_buffer < 0`.
  - `HIGH`: `nominal_buffer < 15` OR `conservative_buffer < 0`.
  - `MODERATE`: `nominal_buffer < 35` OR `conservative_buffer < 15`.
  - `LOW`: Otherwise.
- **Confidence Levels (Independent):**
  - `INSUFFICIENT_DATA`: Missing incoming delay.
  - `LOW`: Railway freshness is `STALE` or `UNKNOWN`.
  - `MEDIUM`: Railway freshness is `AGING` OR weather visibility is `UNAVAILABLE`.
  - `HIGH`: Railway freshness is `RECENT` AND weather is available.
- **Heuristic Risk Index (0–100):** Deterministic summary score explicitly labelled as a heuristic index, **not** a calibrated statistical probability.
