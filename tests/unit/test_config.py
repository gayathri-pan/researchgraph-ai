import pytest
from pydantic import ValidationError

from researchgraph.core.config import Settings


def test_default_settings(monkeypatch):

    monkeypatch.delenv("APP_NAME", raising=False)
    # Test default settings
    settings = Settings(_env_file=None)
    assert settings.app_name == "ResearchGraph AI"


def test_invalid_environment(monkeypatch):
    with pytest.raises(ValidationError):
        Settings(app_env="invalid_env", _env_file=None)


def test_api_key_masking():
    settings = Settings(openai_api_key="test_secret_key", _env_file=None)
    assert "test-secret-key" not in repr(settings)
