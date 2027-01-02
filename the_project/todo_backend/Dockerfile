FROM python:3.13-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN pip install --no-cache-dir Flask==3.1.3 gunicorn==23.0.0 "psycopg[binary]==3.2.13"
COPY --chmod=0444 main.py .
USER 10001:10001
CMD ["sh", "-ec", "exec gunicorn --bind \"${HOST:?}:${PORT:?}\" --workers \"${GUNICORN_WORKERS:?}\" --threads \"${GUNICORN_THREADS:?}\" --access-logfile - main:app"]
