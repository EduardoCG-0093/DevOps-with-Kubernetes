FROM python:3.13-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HOST=0.0.0.0 \
    PORT=8080

RUN python -m pip install --no-cache-dir "psycopg[binary]==3.2.13"

COPY main.py .

EXPOSE 8080

USER 10001:10001

CMD ["python", "main.py"]
