FROM python:3.12-slim

WORKDIR /app

# Instalar uv de forma reproducible
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

COPY pyproject.toml README.md ./
COPY src/ ./src/

RUN uv sync --no-dev \
    && groupadd --system appgroup \
    && useradd --system --gid appgroup --create-home appuser \
    && chown -R appuser:appgroup /app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')" || exit 1

CMD ["uv", "run", "--no-sync", "uvicorn", "audita_ips.adapters.inbound.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
