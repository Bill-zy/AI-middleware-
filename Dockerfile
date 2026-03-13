FROM python:3.11-slim as base

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
COPY src/ ./src/

FROM base as builder

RUN pip install uv && \
    uv sync --no-dev

FROM base

COPY --from=builder /app /app

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

CMD ["uvicorn", "ai_middleware.main:app", "--host", "0.0.0.0", "--port", "8000"]