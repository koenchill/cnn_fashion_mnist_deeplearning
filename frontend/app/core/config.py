"""Frontend paths and public API prefix."""

from __future__ import annotations

import os
from pathlib import Path

# frontend/app/core/config.py -> frontend/ is parents[2]
FRONTEND_ROOT = Path(__file__).resolve().parents[2]
TEMPLATES_DIR = FRONTEND_ROOT / "templates"
STATIC_DIR = FRONTEND_ROOT / "static"

# Browser calls this prefix (same origin). The frontend BFF injects API_TOKEN
# when proxying to BACKEND_BASE. Direct backend URL is only for local CORS demos.
API_BROWSER_BASE = os.getenv("API_BROWSER_BASE", "/api").rstrip("/")
