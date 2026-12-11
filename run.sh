#!/bin/sh
# Ada — Lagos Clinic Line. Creates the venv on first run, then starts the server.
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  python3 -m venv .venv
  .venv/bin/pip install -q -r requirements.txt
fi
if [ -f .env ]; then set -a; . ./.env; set +a; fi
exec .venv/bin/python -m app.server
