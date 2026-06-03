#!/usr/bin/env bash
# FabricShift Lite — launch the web frontend
# Opens http://localhost:8000
set -e
cd "$(dirname "$0")"
echo ""
echo "============================================================"
echo " FabricShift Lite - Web Frontend"
echo "============================================================"
echo " Starting server on http://localhost:8000"
echo " Press Ctrl+C to stop."
echo "============================================================"
echo ""
# Open browser (best-effort)
(sleep 1 && (xdg-open http://localhost:8000 2>/dev/null || open http://localhost:8000 2>/dev/null || start http://localhost:8000)) &
python -m uvicorn web.app:app --host 0.0.0.0 --port 8000 --reload
