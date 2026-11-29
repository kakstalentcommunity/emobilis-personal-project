#!/usr/bin/env bash
set -e

python -m pip install -r backend/requirements.txt
python backend/manage.py migrate --noinput
npm --prefix frontend ci
npm --prefix frontend run build
mkdir -p public
cp -R backend/static public/static
