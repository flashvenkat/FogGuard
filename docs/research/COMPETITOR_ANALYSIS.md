# Competitor Analysis — FogGuard

| Capability | NTES (Official) | Where is My Train | ixigo / ConfirmTkt / RailYatri | FogGuard |
|---|---|---|---|---|
| **Live Train Running Status** | Official source | Yes (NTES + cell-tower/GPS) | Yes (NTES-backed + ML ETA) | Manual entry + Deterministic Demo (no unauthorized scraping) |
| **Connecting Train Buffer Analysis** | No | No | Partial (split-ticket / alternate booking) | **Yes — Nominal & Conservative transfer buffer** |
| **Separate Risk vs. Confidence** | No | No | No | **Yes — Independent Risk & Confidence levels** |
| **Data Freshness & Stale Warnings** | Shows last update time | Shows last update time | Unverified | **Yes — Explicit Recent/Aging/Stale thresholds** |
| **Local Fog & Visibility Context** | No | No | General fog/reschedule alerts | **Yes — Live Open-Meteo visibility + WMO fog codes** |
| **Mobility-Aware Transfer Time** | No | No | No | **Yes — Configurable transfer buffer & mobility needs** |
| **Proactive Risk-Transition Alerts** | Train-level alerts | Train-level alerts | Train-level alerts | **Yes — Connection-level EventBridge + SNS alerts** |

*Note: Capabilities for third-party apps are based on publicly documented features as of 2026; unverified internal behaviors are not assumed.*
