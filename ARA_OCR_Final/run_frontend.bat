@echo off
title ARA OCR - Frontend Dashboard (Vite Dev)
echo ======================================================================
echo Starting ARA OCR Vite Frontend Dashboard...
echo Frontend Dev URL: http://localhost:5173
echo ======================================================================
cd /d "%~dp0\frontend"
if not exist "node_modules" (
    echo Installing frontend dependencies...
    call npm install
)
call npm run dev
pause
