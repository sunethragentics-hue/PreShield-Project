"""API v1 master router configuration.

All version 1 endpoint routers are aggregated here, allowing modular expansion
without directly modifying the application entrypoint (main.py).
"""

from fastapi import APIRouter
from backend.app.api.v1.endpoints import (
    alerts,
    anomalies,
    baselines,
    decision,
    disasters,
    explanation,
    features,
    health,
    learning,
    observations,
    observability,
    pipeline,
    replay,
    state,
)

api_router = APIRouter()

# Health endpoints mounted directly under /api/v1 (e.g. /api/v1/health)
api_router.include_router(health.router)

# Canonical observation ingestion endpoints (/api/v1/observations)
api_router.include_router(observations.router, prefix="/observations")

# Baseline profile endpoints (/api/v1/baselines)
api_router.include_router(baselines.router, prefix="/baselines")

# Anomaly evaluation endpoint (/api/v1/anomalies)
api_router.include_router(anomalies.router, prefix="/anomalies")

# Temporal features endpoint (/api/v1/features)
api_router.include_router(features.router, prefix="/features")

# Hazard state transition evaluation endpoint (/api/v1/state)
api_router.include_router(state.router, prefix="/state")

# Synthetic decision evaluation endpoint (/api/v1/decision)
api_router.include_router(decision.router, prefix="/decision", tags=["Decision"])

# Decision explanation & traceability endpoint (/api/v1/explanation)
api_router.include_router(explanation.router, prefix="/explanation", tags=["Explanation"])

# Analytical orchestration pipeline endpoint (/api/v1/pipeline)
api_router.include_router(pipeline.router, prefix="/pipeline", tags=["Pipeline"])

# Operational alerts & notification orchestration endpoint (/api/v1/alerts)
api_router.include_router(alerts.router, prefix="/alerts", tags=["Alerts"])

# Adaptive baseline & controlled continuous learning endpoint (/api/v1/learning)
api_router.include_router(learning.router, prefix="/learning", tags=["Learning"])

# Pipeline execution observability & audit traces endpoint (/api/v1/observability)
api_router.include_router(observability.router, prefix="/observability", tags=["Observability"])

# Prototype validation & scenario replay endpoint (/api/v1/replay)
api_router.include_router(replay.router, prefix="/replay", tags=["Replay"])

# Multi-disaster profiles, simulation & analytical evaluation (/api/v1/disasters)
api_router.include_router(disasters.router, prefix="/disasters", tags=["Disasters"])





