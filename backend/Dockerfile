# One image for both Railway services:
#   api:    the default command below
#   worker: start command "procrastinate --app=assay.worker.app.app worker"
FROM python:3.13.18-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Dependencies first, so code changes don't reinstall them.
COPY pyproject.toml uv.lock .python-version README.md ./
RUN uv sync --locked --no-dev --no-install-project

# Then the project itself.
COPY alembic.ini ./
COPY migrations ./migrations
COPY src ./src
COPY data ./data
COPY scripts ./scripts
RUN uv sync --locked --no-dev

ENV PATH="/app/.venv/bin:$PATH"

RUN useradd --create-home --uid 10001 app && chown -R app /app
USER app

EXPOSE 8000

# Railway sets PORT. The proxy flags let FastAPI see the real scheme and client.
CMD ["sh", "-c", "uvicorn assay.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
