# syntax=docker/dockerfile:1.4
# Stage 1: Builder
FROM python:3.12-slim AS builder

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends gcc && \
    rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN groupadd -r python && useradd -m -g python python

# Set working directory
WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Copy source code
COPY . .

# Stage 2: Final
FROM python:3.12-slim

# Install PostgreSQL client for healthchecks
RUN apt-get update && apt-get install -y --no-install-recommends postgresql-client && \
    rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN groupadd -r python && useradd -m -g python python

WORKDIR /app

# Copy from builder
COPY --from=builder /app /app

# Switch to non-root user
USER python

# Entrypoint
ENTRYPOINT ["/app/entrypoint.sh"]