FROM node:20-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend .
RUN npm run build

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN apt-get update && apt-get install -y --no-install-recommends libglib2.0-0 && rm -rf /var/lib/apt/lists/*
WORKDIR /srv/dukaandost
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY app app
COPY dashboard dashboard
COPY db db
COPY bot.py dealer_bot.py ./
COPY --from=web /web/dist frontend/dist
# Face models (about 39 MB) and the offline wake-word model (about 54 MB) are downloaded once at build time.
RUN python -m app.faces --download && python -m app.wake --download
CMD ["sh", "-c", "python -m app.init_db && python -m dashboard.app"]
