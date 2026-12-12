"""infra-ascent demo app.

A deliberately small web service that every later phase deploys:
k3s (phase 3), Argo CD (phase 4), Prometheus (phase 5), a GPU node (phase 6), AWS (phase 7).

Endpoints:
  GET /         service name and version
  GET /healthz  liveness: "the process is alive"     -> 200 always
  GET /readyz   readiness: "I can take traffic now"  -> 503 until warm-up is over, then 200
  GET /info     what the container looks like from inside (hostname, user id, Python version)
  GET /metrics  Prometheus metrics: request count and duration per route (RED)
"""

import os
import platform
import socket
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

APP_VERSION = os.getenv("APP_VERSION", "dev")
# Simulated start-up work (loading a model, warming a cache...). Day 1 lesson: started != ready.
WARMUP_SECONDS = float(os.getenv("WARMUP_SECONDS", "0"))

state = {"started_at": 0.0}

# RED metrics. Rate and Errors both come from the counter (errors = status 5xx), Duration from the
# histogram. "route" is the route TEMPLATE (/items/{id}), never the raw URL: one time series per
# route, not one per URL anyone types (that's how cardinality explodes).
REQUESTS = Counter("http_requests_total", "HTTP requests handled", ["method", "route", "status"])
LATENCY = Histogram(
    "http_request_duration_seconds", "Time to handle a request", ["method", "route"]
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Code before `yield` runs once at start-up; code after it runs at shutdown.
    state["started_at"] = time.monotonic()
    yield


app = FastAPI(title="infra-ascent", version=APP_VERSION, lifespan=lifespan)


@app.middleware("http")
async def record_metrics(request: Request, call_next):
    # Runs around every request: start a timer, let the route handle it, then record.
    start = time.perf_counter()
    status = "500"  # if the handler raises, this is what the client ends up seeing
    try:
        response = await call_next(request)
        status = str(response.status_code)
        return response
    finally:
        # `finally` runs whether the handler returned or raised, so errors are counted too.
        route = request.scope.get("route")
        path = route.path if route else "unmatched"  # 404s share one label, not one per URL
        if path != "/metrics":  # don't count Prometheus scraping us
            REQUESTS.labels(request.method, path, status).inc()
            LATENCY.labels(request.method, path).observe(time.perf_counter() - start)


def is_ready() -> bool:
    return time.monotonic() - state["started_at"] >= WARMUP_SECONDS


@app.get("/")
def root() -> dict:
    return {"service": "infra-ascent", "version": APP_VERSION}


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "alive"}


@app.get("/readyz")
def readyz(response: Response) -> dict:
    if not is_ready():
        response.status_code = 503
        return {"status": "warming-up"}
    return {"status": "ready"}


@app.get("/info")
def info() -> dict:
    return {
        "hostname": socket.gethostname(),  # inside Docker: the container ID
        "uid": os.getuid(),  # 0 = root; our image should NOT say 0
        "python": platform.python_version(),
        "version": APP_VERSION,
    }


@app.get("/metrics")
def metrics() -> Response:
    # generate_latest() renders every metric in Prometheus' text format.
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
