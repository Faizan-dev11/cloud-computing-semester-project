FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv

# Dependencies change rarely, so they get their own cached layer.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY wsgi.py docker-entrypoint.sh ./

RUN useradd --system --no-create-home appuser
USER appuser

# The pipelines record which commit and which tool produced the image.
ARG APP_VERSION=local
ARG DEPLOYED_BY=local
ENV APP_ENV=production APP_VERSION=$APP_VERSION DEPLOYED_BY=$DEPLOYED_BY FLASK_APP=wsgi PORT=8000

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD python -c "import os, urllib.request as u; u.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/health', timeout=4)"

ENTRYPOINT ["sh", "/srv/docker-entrypoint.sh"]
