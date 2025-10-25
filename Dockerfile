# Lugar Dockerfile
# Multi-stage build for production optimization

FROM python:3.11-slim as base

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create app directory
WORKDIR /app

# Copy requirements first (for caching)
COPY requirements.txt .

# Install Python dependencies
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Development stage
FROM base as development

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p logs config

# Expose ports
EXPOSE 8000

# Default command (can be overridden in docker-compose)
CMD ["python", "-m", "src.scheduler"]

# Production stage
FROM base as production

# Copy only necessary files
COPY src/ ./src/
COPY migrations/ ./migrations/
COPY config/ ./config/
COPY alembic.ini .

# Create non-root user
RUN useradd -m -u 1000 lugar && \
    chown -R lugar:lugar /app

USER lugar

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

EXPOSE 8000

CMD ["python", "-m", "src.scheduler"]
