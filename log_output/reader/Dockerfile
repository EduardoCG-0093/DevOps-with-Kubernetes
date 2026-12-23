FROM python:3.13-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8080 \
    LOG_FILE=/data/output.log

RUN mkdir -p /data

COPY --chmod=0444 main.py .

EXPOSE 8080

USER 10001:10001

CMD ["python", "main.py"]
