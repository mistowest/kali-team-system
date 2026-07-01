# Dockerfile for CalangoTube API
# Multi-stage build for smaller production image.
# Production CI should pass digest-pinned image refs, for example:
#   --build-arg PYTHON_BUILDER_IMAGE=python:3.12.11-slim-bookworm@sha256:<digest>
#   --build-arg PYTHON_RUNTIME_IMAGE=python:3.12.11-slim-bookworm@sha256:<digest>

ARG PYTHON_BUILDER_IMAGE
ARG PYTHON_RUNTIME_IMAGE

# Stage 1: Build stage
FROM ${PYTHON_BUILDER_IMAGE} AS builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.prod.lock .
RUN pip install --user --no-cache-dir --require-hashes -r requirements.prod.lock

# Stage 2: Production stage
FROM ${PYTHON_RUNTIME_IMAGE}

WORKDIR /app

RUN useradd --create-home --shell /bin/bash appuser

COPY --from=builder /root/.local /home/appuser/.local
COPY . .

RUN chown -R appuser:appuser /app && chmod +x /app/entrypoint.sh
USER appuser

ENV PATH=/home/appuser/.local/bin:$PATH
EXPOSE 8000
ENTRYPOINT ["/app/entrypoint.sh"]
