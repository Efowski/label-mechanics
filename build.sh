#!/usr/bin/env bash

set -o errexit

# Build React frontend
cd frontend

npm ci
npm run build

cd ..

# Install Python dependencies
pip install -r requirements.txt

# Prepare Django
cd backend

python manage.py collectstatic --noinput
python manage.py migrate


# Create initial administrator if requested
if [ -n "${DJANGO_SUPERUSER_USERNAME:-}" ] && [ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]; then
    python manage.py shell -c '
import os
from django.contrib.auth import get_user_model

User = get_user_model()
username = os.environ["DJANGO_SUPERUSER_USERNAME"]

if not User.objects.filter(username=username).exists():
    User.objects.create_superuser(
        username=username,
        email=os.environ["DJANGO_SUPERUSER_EMAIL"],
        password=os.environ["DJANGO_SUPERUSER_PASSWORD"],
    )
    print("Administrator created successfully.")
else:
    print("Administrator already exists.")
'
fi