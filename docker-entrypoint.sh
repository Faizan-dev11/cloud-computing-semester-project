#!/bin/sh
# Prepare the database, then replace this shell with the web server.
set -e
flask init-db
exec gunicorn --bind "0.0.0.0:${PORT}" --workers 2 --no-control-socket --access-logfile - --error-logfile - wsgi:app
