@echo off
cd /d %~dp0..
py -3.11 -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
