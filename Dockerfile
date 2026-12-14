FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATABASE_PATH=/app/data/pibble.sqlite3
WORKDIR /app

COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN mkdir -p /app/data && useradd --create-home --uid 10001 bot && chown -R bot:bot /app
USER bot

VOLUME ["/app/data"]
CMD ["python", "-u", "main.py"]
