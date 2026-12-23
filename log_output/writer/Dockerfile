FROM python:3.13-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    LOG_FILE=/data/output.log

RUN mkdir -p /data && \
    chown 10001:10001 /data

COPY --chmod=0444 main.py .

USER 10001:10001

CMD ["python", "main.py"]
