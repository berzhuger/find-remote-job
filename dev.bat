@echo off
cd /d "%~dp0"
start "Backend :8000" cmd /k "cd backend && python -m uvicorn main:app --reload --port 8000"
start "Frontend :5173" cmd /k "cd frontend && npm run dev"
echo Open http://localhost:5173
