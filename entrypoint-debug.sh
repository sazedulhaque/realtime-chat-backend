#!/bin/sh
set -e

echo "🚀 Waiting for PostgreSQL to be ready..."
until pg_isready -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER"; do
  echo "⏳ Still waiting for PostgreSQL..."
  sleep 2
done
echo "✅ PostgreSQL is ready!"

# Wait for Redis using redis-cli
echo "🚀 Waiting for Redis..."
until redis-cli -h redis ping | grep -q PONG; do
  echo "⏳ Still waiting for Redis..."
  sleep 2
done
echo "✅ Redis is ready!"

# Apply database migrations
echo "⚙️ Applying database migrations..."
python manage.py migrate --noinput

# Collect static files (only if not already collected)
if [ ! -d "/app/staticfiles/admin" ]; then
  echo "🎨 Collecting static files..."
  python manage.py collectstatic --noinput --clear
else
  echo "ℹ️ Static files already collected, skipping..."
fi

# Create superuser if none exists (Only for dev/stage)
echo "👤 Checking for superuser..."
python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(is_superuser=True).exists():
  User.objects.create_superuser(
    username='admin',
    email='admin@chat.com',
    password='admin123'
  )
  print('✅ Superuser created: admin/admin123')
else:
  print('ℹ️ Superuser already exists')
"

echo "🐛 Starting Daphne with debugpy on port 5678..."

# Start debugpy and wait for client, then run daphne
exec python -m debugpy --listen 0.0.0.0:5678 --wait-for-client -m daphne -b 0.0.0.0 -p 8000 conf.asgi:application
