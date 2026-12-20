FROM node:22-alpine AS web
WORKDIR /ui
COPY ui/ .
RUN npm ci && npx tsc && npx vite build
FROM docker:cli AS engine
FROM python:3.12-slim
WORKDIR /service
COPY --from=engine /usr/local/bin/docker /usr/local/bin/docker
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY main.py .
COPY core core
COPY demo demo
COPY --from=web /ui/dist ui/dist
CMD ["python","-m","uvicorn","main:app","--host","0.0.0.0","--port","8000"]
