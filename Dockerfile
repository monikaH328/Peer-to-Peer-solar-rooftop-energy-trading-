# Multi-stage Dockerfile for P2P Solar Energy Trading System with AI Integration

# Stage 1: Base Python environment
FROM python:3.11-slim as base

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN groupadd -r trading && useradd -r -g trading trading

# Set working directory
WORKDIR /app

# Stage 2: Dependencies
FROM base as dependencies

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Stage 3: Development environment
FROM dependencies as development

# Install development dependencies
RUN pip install --no-cache-dir \
    pytest \
    pytest-asyncio \
    pytest-cov \
    black \
    flake8 \
    mypy \
    jupyter

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p /app/data /app/logs /app/config && \
    chown -R trading:trading /app

# Switch to non-root user
USER trading

# Expose ports
EXPOSE 8000 8080

# Default command for development
CMD ["python", "main.py"]

# Stage 4: Production environment
FROM dependencies as production

# Copy only necessary application files
COPY p2p/ ./p2p/
COPY config/ ./config/
COPY main.py .
COPY requirements.txt .

# Create necessary directories with proper permissions
RUN mkdir -p /app/data /app/logs && \
    chown -R trading:trading /app

# Switch to non-root user
USER trading

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Expose MCP server port
EXPOSE 8000

# Production command
CMD ["python", "main.py", "--environment", "production"]

# Stage 5: Testing environment
FROM dependencies as testing

# Install testing dependencies
RUN pip install --no-cache-dir \
    pytest \
    pytest-asyncio \
    pytest-cov \
    pytest-mock

# Copy application code
COPY . .

# Create test directories
RUN mkdir -p /app/test_data /app/test_logs && \
    chown -R trading:trading /app

# Switch to non-root user
USER trading

# Default command for testing
CMD ["python", "-m", "pytest", "-v", "--cov=p2p"]