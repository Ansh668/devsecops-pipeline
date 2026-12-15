# Stage 1: Builder
FROM python:3.12-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip setuptools wheel && \
    pip install --no-cache-dir --prefix=/install -r requirements.txt

# Stage 2: Production Runtime
FROM python:3.12-slim
WORKDIR /app

# Apply latest Debian OS security updates
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/*

# Create non-root user and writable SQLite directory
RUN useradd -m appuser && mkdir -p /app/data && chown -R appuser:appuser /app/data
COPY --from=builder /install /usr/local
COPY app/ ./app/

ENV DB_DIR=/app/data
USER appuser
EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app.app:app"]
