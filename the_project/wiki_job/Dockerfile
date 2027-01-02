FROM python:3.13-slim
WORKDIR /app
COPY --chmod=0444 reminder.py .
USER 10001:10001
CMD ["python", "-Bu", "reminder.py"]
