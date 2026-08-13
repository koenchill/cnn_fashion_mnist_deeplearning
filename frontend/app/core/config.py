"""Frontend paths and public API prefix."""

from __future__ import annotations

import os
from pathlib import Path

# frontend/app/core/config.py -> frontend/ is parents[2]
FRONTEND_ROOT = Path(__file__).resolve().parents[2]
TEMPLATES_DIR = FRONTEND_ROOT / "templates"
STATIC_DIR = FRONTEND_ROOT / "static"

# Browser calls this prefix. Behind nginx it is /api (rewritten to the backend).
# Locally, start_frontend.bat sets this to http://127.0.0.1:8000.
API_BROWSER_BASE = os.getenv("API_BROWSER_BASE", "/api").rstrip("/")
