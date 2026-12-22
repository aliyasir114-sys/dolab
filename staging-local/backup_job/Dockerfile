# The backup and restore tools of the closed trial (notice #184): PostgreSQL 16's own pg_dump and
# pg_restore, with the Python and the pinned packages of the API image. Both are Debian 13, and
# nothing is downloaded here. Build the API image first (backup.py does).
FROM dolab-api:staging-local AS api

FROM postgres:16
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY --from=api /usr/local /usr/local
COPY --from=api /app/dbtools/bootstrap.sql /bootstrap.sql
# Fails the build, not a backup, if the two images ever stop fitting together.
RUN ldconfig && python -c "import boto3, cryptography, psycopg, ssl" && pg_dump --version && pg_restore --version
WORKDIR /job
COPY sealed.py archive.py job.py load.py ./
ENTRYPOINT ["python"]
CMD ["job.py", "loop"]
