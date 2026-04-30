#!/usr/bin/env bash
ROOT="$(cd "$(dirname "$0")" && pwd)"

cleanup() {
  echo ""
  echo "Shutting down..."
  kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null
  exit 0
}
trap cleanup SIGINT SIGTERM

echo ">> Backend  → http://localhost:8000"
cd "$ROOT/backend"
python -m uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!

echo ">> Frontend → http://localhost:5173"
cd "$ROOT/frontend"
npm run dev &
FRONTEND_PID=$!

echo ""
echo "Both servers running. Open http://localhost:5173"
echo "Ctrl+C to stop both."
echo ""

wait
