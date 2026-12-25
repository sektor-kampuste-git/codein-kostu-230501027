import pytest

from recipe_assistant import config


def test_paths_point_into_project():
    assert (config.ROOT / "pyproject.toml").is_file()
    assert config.DICTIONARY_CSV.is_file()
    assert config.MIGRATIONS_DIR.is_dir()
    assert config.PROCESSED_JSONL.parent == config.ROOT / "data" / "processed"


def test_db_settings_from_env(monkeypatch):
    monkeypatch.setenv("POSTGRES_HOST", "db.local")
    monkeypatch.setenv("POSTGRES_PORT", "5433")
    monkeypatch.setenv("POSTGRES_USER", "u")
    monkeypatch.setenv("POSTGRES_PASSWORD", "p")
    monkeypatch.setenv("POSTGRES_DB", "d")
    s = config.db_settings()
    assert (s.host, s.port, s.user, s.password, s.dbname) == ("db.local", 5433, "u", "p", "d")
    assert config.db_settings(dbname="other").dbname == "other"


def test_safe_defaults_and_password_required(monkeypatch):
    for k in ("POSTGRES_HOST", "POSTGRES_PORT", "POSTGRES_USER", "POSTGRES_DB", "POSTGRES_PASSWORD"):
        monkeypatch.delenv(k, raising=False)
    with pytest.raises(RuntimeError, match="POSTGRES_PASSWORD"):
        config.db_settings()
    monkeypatch.setenv("POSTGRES_PASSWORD", "p")
    s = config.db_settings()
    assert (s.host, s.port, s.user, s.dbname) == ("127.0.0.1", 5432, "recipe", "recipes")


def test_password_not_in_repr(monkeypatch):
    monkeypatch.setenv("POSTGRES_PASSWORD", "gizli-sifre")
    assert "gizli-sifre" not in repr(config.db_settings())
