from __future__ import annotations

import os

from dotenv import load_dotenv

from .exceptions import ConfigurationError

# Mapping of service config keys to environment variable names
_ENV_MAP = {
    "pathao": {
        "user": "PATHAO_USER",
        "password": "PATHAO_PASSWORD",
    },
    "steadfast": {
        "user": "STEADFAST_USER",
        "password": "STEADFAST_PASSWORD",
    },
    # RedX disabled: now requires OTP verification
    # "redx": {
    #     "phone": "REDX_PHONE",
    #     "password": "REDX_PASSWORD",
    # },
}

_REQUIRED_KEYS = {
    "pathao": ["user", "password"],
    "steadfast": ["user", "password"],
    # "redx": ["phone", "password"],  # Disabled: OTP required
}


def load_config(overrides: dict | None = None) -> dict:
    """Load configuration from environment variables, with optional overrides.

    Loads a .env file if present, reads the courier credentials from
    environment variables, then merges any explicit overrides on top.

    Returns:
        dict with keys 'pathao', 'steadfast', each containing
        their respective credential fields.
    """
    load_dotenv()

    config: dict = {}
    for service, keys in _ENV_MAP.items():
        config[service] = {}
        for key, env_var in keys.items():
            config[service][key] = os.getenv(env_var, "")

    if overrides:
        for service, values in overrides.items():
            if service in config and isinstance(values, dict):
                config[service].update(values)

    return config


def validate_config(config: dict, service: str) -> None:
    """Validate that all required config keys for a service are present and non-empty.

    Raises:
        ConfigurationError: If any required key is missing or empty.
    """
    required = _REQUIRED_KEYS.get(service, [])
    service_config = config.get(service, {})

    for key in required:
        if not service_config.get(key):
            env_var = _ENV_MAP.get(service, {}).get(key, key.upper())
            raise ConfigurationError(
                f"The config key '{service}.{key}' is required but not set. "
                f"Set the {env_var} environment variable or pass it in the config dict."
            )
