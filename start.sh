#!/bin/bash
# ─── SEO Analyzer Startup Script ───────────────────────────
# Usage: ./start.sh [port]

PORT=${1:-8000}
cd "$(dirname "$0")/backend"

echo "Starting SEO Analyzer on port $PORT..."
uvicorn main:app --host 0.0.0.0 --port $PORT --reload
