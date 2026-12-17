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


