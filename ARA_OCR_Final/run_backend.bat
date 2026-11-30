@echo off
title ARA OCR - FastAPI Backend & Unified Dashboard
echo ======================================================================
echo Starting ARA OCR Phase II FastAPI Server...
echo Dashboard & API URL: http://localhost:8000
echo Swagger API Docs:    http://localhost:8000/docs
echo ======================================================================
cd /d "%~dp0\backend"
if exist "..\.venv\Scripts\python.exe" (
    "..\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 0.0.0.0 --port 8000
) else (
    python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
)
pause
