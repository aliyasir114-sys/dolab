#!/bin/sh
# PostgreSQL set-up for the local staging (notice #129). Runs once, when the database volume is
# first made (the image's /docker-entrypoint-initdb.d). The same bootstrap as AWS will get
# (services/api/dbtools/bootstrap.sql), then one password per login role, and UTC.
set -eu
psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /bootstrap/bootstrap.sql
psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -q \
  -v deploy="$PG_DEPLOY_PASSWORD" -v app="$PG_APP_PASSWORD" -v reconciler="$PG_RECONCILER_PASSWORD" \
  -v cleaner="$PG_FILE_CLEANER_PASSWORD" -v restorer="$PG_RESTORER_PASSWORD" <<'SQL'
ALTER ROLE dolab_deploy PASSWORD :'deploy';
ALTER ROLE dolab_app PASSWORD :'app';
ALTER ROLE dolab_reconciler PASSWORD :'reconciler';
ALTER ROLE dolab_file_cleaner PASSWORD :'cleaner';
ALTER ROLE dolab_restorer PASSWORD :'restorer';
ALTER DATABASE dolab SET timezone TO 'UTC';
SQL
echo "roles ready"
