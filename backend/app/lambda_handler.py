from __future__ import annotations

import asyncio
from typing import Any

from mangum import Mangum
from app.main import app
from app.api.routes import _journey_service

# API Gateway HTTP API -> FastAPI Lambda entrypoint
api_handler = Mangum(app, lifespan="off")


def monitoring_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """AWS EventBridge scheduled Lambda handler for bounded reassessment of active monitored journeys."""
    alerts = asyncio.run(_journey_service.refresh_monitored_journeys(owner_hash=None, limit=25))
    return {
        "statusCode": 200,
        "monitoredAlertsGenerated": len(alerts),
        "alertIds": [a.alertId for a in alerts],
    }
