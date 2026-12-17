# syntax=docker/dockerfile:1
# infra-ascent app image: multi-stage, slim, non-root.
# Build:  docker build --pull -t infra-ascent-app:0.1.0 --build-arg APP_VERSION=0.1.0 .

ARG PYTHON_VERSION=3.14

# ---------- Stage 1: builder ----------
# Has pip and any build tools. Installs dependencies into a self-contained virtualenv.
FROM python:${PYTHON_VERSION}-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy ONLY the requirements first: this layer (and the slow pip install below) is reused
# from cache until requirements.txt changes, however often the app code changes.
COPY app/requirements.txt /tmp/requirements.txt
RUN pip install -r /tmp/requirements.txt \
 && pip uninstall -y pip

# ---------- Stage 2: runtime ----------
# Starts clean. Only the finished virtualenv and the app code are copied in.
FROM python:${PYTHON_VERSION}-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

# Security patches released since the base image was built (Day 2 scan: OpenSSL, zstd).
# OS_PATCH_DATE changes daily in CI. Without it, this layer comes from the build cache for as long as
# the base image digest doesn't change, and the upgrade never actually runs (CVE-2026-150246, Dec 2026).
ARG OS_PATCH_DATE=local
RUN echo "OS security patches as of ${OS_PATCH_DATE}" \
 && apt-get update \
 && apt-get upgrade -y --no-install-recommends \
 && rm -rf /var/lib/apt/lists/*

# The app never calls pip at run time; removing it also removes its bundled urllib3/msgpack/setuptools.
RUN /usr/local/bin/python -m pip uninstall -y pip

# A fixed, high UID: never 0 (root), and not clashing with users on the host.
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin appuser

WORKDIR /srv
COPY --from=builder /opt/venv /opt/venv
COPY app/ ./app/

ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION}
LABEL org.opencontainers.image.source="https://github.com/AtticusArquette/infra-ascent" \
      org.opencontainers.image.version="${APP_VERSION}"

USER 10001
EXPOSE 8000

# Docker marks the container healthy only once /readyz answers 200 (started != ready).
HEALTHCHECK --interval=5s --timeout=3s --start-period=5s --retries=3 \
  CMD ["python", "-c", "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/readyz', timeout=2).status == 200 else 1)"]

# Exec form (JSON array): uvicorn is PID 1 and receives SIGTERM directly on `docker stop`.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
