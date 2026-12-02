#!/usr/bin/env bash
set -e

python -m pip install -r backend/requirements.txt
python backend/manage.py migrate --noinput
npm --prefix frontend ci
npm --prefix frontend run build
python backend/manage.py collectstatic --noinput
mkdir -p public
cp -R backend/staticfiles/. public/static/
cp -R backend/static/. public/static/
