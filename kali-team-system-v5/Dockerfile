<<<<<<< HEAD:kali-team-system-v5/Dockerfile
# Dockerfile for CalangoTube API
# Multi-stage build for smaller production image

# Stage 1: Build stage
FROM python:3.12-slim AS builder

# Set working directory
WORKDIR /app
=======
# syntax=docker/dockerfile:1.4
# Stage 1: Builder
FROM python:3.12-slim AS builder
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:Dockerfile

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

<<<<<<< HEAD:kali-team-system-v5/Dockerfile
# Install postgresql-client for pg_isready
RUN apt-get update && apt-get install -y postgresql-client && rm -rf /var/lib/apt/lists/*

# Copy installed packages from builder
COPY --from=builder /root/.local /home/appuser/.local

# Copy application code
=======
# Copy source code
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:Dockerfile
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