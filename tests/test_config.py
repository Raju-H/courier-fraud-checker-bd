import os

import pytest

from courier_fraud_checker_bd.config import load_config, validate_config
from courier_fraud_checker_bd.exceptions import ConfigurationError


class TestLoadConfig:
    """Tests for configuration loading."""

    def test_load_from_env(self, monkeypatch):
        """Config should be populated from environment variables."""
        monkeypatch.setenv("PATHAO_USER", "pathao_user")
        monkeypatch.setenv("PATHAO_PASSWORD", "pathao_pass")
        monkeypatch.setenv("STEADFAST_USER", "sf_user")
        monkeypatch.setenv("STEADFAST_PASSWORD", "sf_pass")
        monkeypatch.setenv("REDX_PHONE", "01712345678")
        monkeypatch.setenv("REDX_PASSWORD", "redx_pass")

        config = load_config()

        assert config["pathao"]["user"] == "pathao_user"
        assert config["pathao"]["password"] == "pathao_pass"
        assert config["steadfast"]["user"] == "sf_user"
        assert config["steadfast"]["password"] == "sf_pass"
        assert config["redx"]["phone"] == "01712345678"
        assert config["redx"]["password"] == "redx_pass"

    def test_overrides_take_precedence(self, monkeypatch):
        """Explicit overrides should replace env values."""
        monkeypatch.setenv("PATHAO_USER", "from_env")
        monkeypatch.setenv("PATHAO_PASSWORD", "from_env")

        config = load_config(overrides={
            "pathao": {"user": "from_override", "password": "from_override"},
        })

        assert config["pathao"]["user"] == "from_override"
        assert config["pathao"]["password"] == "from_override"

    def test_missing_env_returns_empty_strings(self, monkeypatch):
        """Missing env vars should produce empty strings, not errors."""
        monkeypatch.delenv("PATHAO_USER", raising=False)
        monkeypatch.delenv("PATHAO_PASSWORD", raising=False)

        config = load_config()
        assert config["pathao"]["user"] == ""
        assert config["pathao"]["password"] == ""


class TestValidateConfig:
    """Tests for configuration validation."""

    def test_valid_config_passes(self):
        config = {
            "pathao": {"user": "u", "password": "p"},
            "steadfast": {"user": "u", "password": "p"},
            "redx": {"phone": "01712345678", "password": "p"},
        }
        validate_config(config, "pathao")  # Should not raise
        validate_config(config, "steadfast")
        validate_config(config, "redx")

    def test_missing_key_raises(self):
        config = {"pathao": {"user": "", "password": "p"}}
        with pytest.raises(ConfigurationError, match="pathao.user"):
            validate_config(config, "pathao")

    def test_missing_service_raises(self):
        with pytest.raises(ConfigurationError):
            validate_config({}, "pathao")
