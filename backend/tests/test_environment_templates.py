from pathlib import Path
import re

import pytest
from dotenv import dotenv_values

from config.settings import Settings

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("template", [".env.example", "backend/.env.docker.example"])
def test_backend_templates_cover_settings_and_startup_values(template, monkeypatch):
    values = dotenv_values(ROOT / template)
    expected = {field.upper() for field in Settings.model_fields}
    assert expected <= values.keys()
    readme = (ROOT / "README.md").read_text()
    assert all(f"{field}=" in readme for field in expected)
    for field in expected:
        monkeypatch.delenv(field, raising=False)
    config = Settings(_env_file=ROOT / template)
    assert config.database_url.startswith("postgresql://")
    assert config.supabase_url.startswith(("http://", "https://"))
    assert config.supabase_jwks_url.endswith("/auth/v1/.well-known/jwks.json")
    assert config.embedding_dim == 1024
    assert config.cors_origins


def test_frontend_template_covers_browser_configuration_without_private_keys():
    used = set()
    for source in (ROOT / "frontend/src").rglob("*"):
        if source.suffix in {".ts", ".tsx"}:
            used.update(re.findall(r"import\.meta\.env\.(VITE_\w+)", source.read_text()))
    values = dotenv_values(ROOT / "frontend/.env.example")
    assert used <= values.keys()
    assert all(f"{name}=" in (ROOT / "README.md").read_text() for name in used)
    assert all(values[name] for name in used)
    assert not any("SERVICE_ROLE" in name or "SECRET" in name for name in values)
    assert not values["VITE_SUPABASE_ANON_KEY"].startswith("sb_secret_")
