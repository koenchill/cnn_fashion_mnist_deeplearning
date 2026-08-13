@echo off
cd /d %~dp0..
set API_BROWSER_BASE=/api
set BACKEND_BASE=http://127.0.0.1:8000
python -m uvicorn frontend.app.main:app --reload --host 127.0.0.1 --port 8001
