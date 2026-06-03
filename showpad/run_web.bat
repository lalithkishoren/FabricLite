@echo off
REM FabricShift Lite — launch the web frontend
REM Opens http://localhost:8000

cd /d "%~dp0"
echo.
echo ============================================================
echo  FabricShift Lite - Web Frontend
echo ============================================================
echo  Starting server on http://localhost:8000
echo  Press Ctrl+C to stop.
echo ============================================================
echo.
start "" http://localhost:8000
python -m uvicorn web.app:app --host 0.0.0.0 --port 8000 --reload
