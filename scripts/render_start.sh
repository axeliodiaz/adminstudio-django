#!/bin/sh
set -e

# Bind HTTP immediately so Render's deploy health check passes. Remote
# Postgres (DATABASE_URL / Supabase) migrate can take minutes and must not
# block port 80.
#
# The demo and FAQ seeds used to run here on every start. On the free plan the
# service spins down after ~15 min idle, so every cold start repeated them and
# the API answered 429s while they ran. They now run on demand (STU-488):
#   python manage.py seed_demo_data
(
  python manage.py migrate --noinput
  python manage.py createcachetable
  python manage.py ensure_superuser
  python manage.py load_versioned_fixtures || echo "load_versioned_fixtures failed; continuing with seeds"
  python manage.py refresh_reports --resume || echo "refresh_reports failed; continuing"
) &

exec gunicorn adminstudio_django.wsgi:application \
  --bind 0.0.0.0:80 \
  --workers 2 \
  --threads 2 \
  --timeout 120 \
  --preload
