FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /uvx /usr/local/bin/

WORKDIR /app

ENV UV_PYTHON_DOWNLOADS=0 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

COPY pyproject.toml uv.lock ./

RUN uv sync --locked --no-dev --no-install-project

COPY README.md ./
COPY src/ ./src/

RUN uv sync --locked --no-dev --no-editable

EXPOSE 8080

USER 10001:10001

CMD ["/app/.venv/bin/the-project"]
