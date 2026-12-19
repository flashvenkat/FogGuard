from __future__ import annotations

import logging
import os
import uuid
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router

logging.basicConfig(
    level=os.getenv("FOGGUARD_LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

app = FastAPI(
    title="FogGuard — Winter Travel Intelligence API",
    version="1.0.0",
    description=(
        "Uncertainty-aware winter railway connection risk assessment API. "
        "Not an official Indian Railways service."
    ),
    docs_url="/docs",
    openapi_url="/openapi.json",
)

raw_origins = os.getenv(
    "FOGGUARD_CORS_ORIGINS", "http://localhost:5173,http://localhost:4173"
)
allowed_origins = [o.strip() for o in raw_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Content-Type", "X-Request-Id", "X-Session-Token"],
)


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    req_id = request.headers.get("X-Request-Id", f"req-{uuid.uuid4().hex[:10]}")
    response = await call_next(request)
    response.headers["X-Request-Id"] = req_id
    return response


app.include_router(router)
