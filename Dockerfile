# TUI Travel Agent - Multi-stage Docker Build

FROM python:3.10-slim as base

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    make \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Create app directory
WORKDIR /app

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# ===== DEVELOPMENT STAGE =====
FROM base as development

# Install development dependencies
RUN pip install --no-cache-dir pytest pytest-asyncio black flake8 mypy

# Copy source code
COPY . .

# Create necessary directories
RUN mkdir -p data/raw data/processed data/models logs

# Expose ports for all services
EXPOSE 8001 8002 8003

# Default command for development
CMD ["python", "run_bot.py"]

# ===== PRODUCTION STAGE =====
FROM base as production

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Copy source code
COPY --chown=appuser:appuser . .

# Create necessary directories with proper permissions
RUN mkdir -p data/raw data/processed data/models logs && \
    chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8001/health || exit 1

# Expose ports
EXPOSE 8001 8002 8003

# Production command
CMD ["python", "run_bot.py"]

# ===== API-SPECIFIC STAGES =====
FROM production as forecasting-api
EXPOSE 8001
CMD ["python", "run_forecasting_api.py"]

FROM production as sentiment-api  
EXPOSE 8002
CMD ["python", "run_sentiment_api.py"]

FROM production as recommender-api
EXPOSE 8003
CMD ["python", "run_recommender_api.py"]