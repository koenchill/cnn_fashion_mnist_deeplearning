"""Unit: frontend config and UI/API separation."""

from __future__ import annotations

from frontend.app.core.config import FRONTEND_ROOT, STATIC_DIR, TEMPLATES_DIR


def test_frontend_template_and_static_dirs_exist():
    assert (TEMPLATES_DIR / "index.html").is_file()
    assert (STATIC_DIR / "app.js").is_file()
    assert (STATIC_DIR / "styles.css").is_file()
    assert FRONTEND_ROOT.name == "frontend"


def test_api_browser_base_defaults_to_nginx_prefix(monkeypatch):
    monkeypatch.delenv("API_BROWSER_BASE", raising=False)
    monkeypatch.setenv("API_BROWSER_BASE", "/api/")
    import importlib

    import frontend.app.core.config as config

    importlib.reload(config)
    assert config.API_BROWSER_BASE == "/api"
    monkeypatch.delenv("API_BROWSER_BASE", raising=False)
    importlib.reload(config)


def test_frontend_does_not_import_backend_or_tensorflow():
    sources = []
    for path in (FRONTEND_ROOT / "app").rglob("*.py"):
        sources.append(path.read_text(encoding="utf-8"))
    blob = "\n".join(sources)
    assert "from backend" not in blob
    assert "import backend" not in blob
    assert "import tensorflow" not in blob
    assert "tflite" not in blob.lower()
    assert "install_exception_handlers" in blob
