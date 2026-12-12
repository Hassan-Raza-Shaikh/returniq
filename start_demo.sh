#!/usr/bin/env bash
set -e
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
  .venv/bin/pip install -r backend/requirements.txt
fi
cd backend
../.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
