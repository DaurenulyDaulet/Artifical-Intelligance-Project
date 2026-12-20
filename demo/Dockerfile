FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends postgresql && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir fastapi sqlalchemy "psycopg[binary]" pytest httpx
COPY start.sh /start.sh
USER postgres
WORKDIR /tmp
ENV PYTHONDONTWRITEBYTECODE=1
ENTRYPOINT ["sh","/start.sh"]
