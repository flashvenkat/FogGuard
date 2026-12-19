# Threat Model — FogGuard

| Threat / Risk | Category | Mitigation Implemented | Residual Risk |
|---|---|---|---|
| **IDOR / Unauthorized Journey Access** | Broken Access Control | Scoped `X-Session-Token` ownership binding on journey creation; `403 Forbidden` on mismatched/missing tokens for private journeys; `/monitoring/run` scoped to caller session. | Browser `localStorage` session model (no user accounts) |
| **Unauthorized CORS origin** | API Abuse | Restricted `FOGGUARD_CORS_ORIGINS` env var; `allow_credentials=False`; explicit `GET/POST/PATCH/OPTIONS` | Local dev allows `localhost:5173` |
| **Injection / Malformed Inputs** | Input Validation | Pydantic v2 strict field types, regex date validation (`YYYY-MM-DD`), integer bounds (`ge=0, le=1440`) | None in current surface |
| **XSS via User-Entered Train Names** | Client Injection | React JSX automatic escaping; no `dangerouslySetInnerHTML` | None |
| **Credential / Secret Exposure** | Secrets | `.env` excluded in `.gitignore`; zero hardcoded AWS keys; `.env.example` uses placeholders | Manual check before git push |
| **Excessive IAM Permissions** | Cloud IAM | `infrastructure/template.yaml` scopes Lambda policies to specific DynamoDB tables & SNS topic | Requires review on prod deploy |
| **Unbounded Data Retention** | Privacy / Cost | DynamoDB TTL (`expiresAt`) on Journeys (3 days) and WeatherCache (15 min) | TTL deletion is asynchronous |
| **Notification Spam / Abuse** | Availability | Alert deduplication key (SHA-256) + configurable cooldown (`ALERT_COOLDOWN_MINUTES`) | In-memory rate limit resets on cold start |
