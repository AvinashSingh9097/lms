# ---- Base: shared by both dev and prod ----
FROM python:3.12-slim AS base

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ---- Dev: hot reload, runs as root (fine for local development) ----
FROM base AS dev

COPY app ./app
RUN mkdir -p /app/data /app/uploads

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# ---- Prod: non-root user, no reload - this is what CI builds and ships ----
FROM base AS prod

RUN useradd --create-home --shell /bin/bash appuser

COPY app ./app
RUN mkdir -p /app/data /app/uploads && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
