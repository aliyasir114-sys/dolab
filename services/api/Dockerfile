# DOLAB API image (step H3, notice #97). One container per API instance (plan 6: two or more,
# stateless). Configuration comes only from the environment at run time: no secret, and no restore
# generation, is baked in. The deploy gate (ops/deploy_gate.py) injects DOLAB_RESTORE_GENERATION
# from ops/restore-generations.json on main, and reads /app/release.json from this image to decide
# whether it may be deployed at all.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app
COPY requirements.txt constraints.txt ./
RUN pip install -r requirements.txt -c constraints.txt

COPY app ./app
COPY migrations ./migrations
COPY dbtools ./dbtools
COPY alembic.ini release.json ./

LABEL org.opencontainers.image.title="dolab-api" \
      dolab.supports_restore_generation="true"

RUN useradd --system --uid 10001 --home-dir /app dolab \
    && mkdir -p /data && chown dolab:dolab /data
# /data: where a development or demo deployment keeps its SQLite file, photos and local ledger
# (docs/ops/demo.md). A real deployment uses PostgreSQL and S3 and leaves it empty.
USER dolab

EXPOSE 8000
# Migrations are not run here: the deploy runs "alembic upgrade head" once, as dolab_deploy,
# before any new instance starts (ops/deploy.md).
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "127.0.0.1"]
