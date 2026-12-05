"""infra-ascent demo app.

A deliberately small web service that every later phase deploys:
k3s (phase 3), Argo CD (phase 4), Prometheus (phase 5), a GPU node (phase 6), AWS (phase 7).

Endpoints:
  GET /         service name and version
  GET /healthz  liveness: "the process is alive"     -> 200 always
  GET /readyz   readiness: "I can take traffic now"  -> 503 until warm-up is over, then 200
  GET /info     what the container looks like from inside (hostname, user id, Python version)
"""
import os
import platform
import socket
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response

APP_VERSION = os.getenv("APP_VERSION", "dev")
# Simulated start-up work (loading a model, warming a cache...). Day 1 lesson: started != ready.
WARMUP_SECONDS = float(os.getenv("WARMUP_SECONDS", "0"))

state = {"started_at": 0.0}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Code before `yield` runs once at start-up; code after it runs at shutdown.
    state["started_at"] = time.monotonic()
    yield


app = FastAPI(title="infra-ascent", version=APP_VERSION, lifespan=lifespan)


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
        "uid": os.getuid(),                # 0 = root; our image should NOT say 0
        "python": platform.python_version(),
        "version": APP_VERSION,
    }
