"""Courier Fraud Checker BD - Detect fraudulent orders across Bangladeshi courier services."""

from __future__ import annotations

from .config import load_config, validate_config
from .exceptions import ConfigurationError, ValidationError
from .services.pathao import PathaoService
from .services.redx import RedxService
from .services.steadfast import SteadfastService

__version__ = "0.1.1"
__all__ = [
    "CourierFraudChecker",
    "check",
    "PathaoService",
    "SteadfastService",
    "RedxService",
    "ConfigurationError",
    "ValidationError",
]


class CourierFraudChecker:
    """Main entry point for checking customer fraud across all couriers.

    Usage::

        checker = CourierFraudChecker()  # reads credentials from env vars
        result = checker.check("01712345678")

        # Or with explicit config:
        checker = CourierFraudChecker(config={
            "pathao": {"user": "...", "password": "..."},
            "steadfast": {"user": "...", "password": "..."},
            "redx": {"phone": "...", "password": "..."},
        })
    """

    def __init__(self, config: dict | None = None) -> None:
        self._config = load_config(config)

        validate_config(self._config, "pathao")
        validate_config(self._config, "steadfast")
        validate_config(self._config, "redx")

        self._pathao = PathaoService(
            username=self._config["pathao"]["user"],
            password=self._config["pathao"]["password"],
        )
        self._steadfast = SteadfastService(
            email=self._config["steadfast"]["user"],
            password=self._config["steadfast"]["password"],
        )
        self._redx = RedxService(
            phone=self._config["redx"]["phone"],
            password=self._config["redx"]["password"],
        )

    def check(self, phone_number: str) -> dict:
        """Check a customer's delivery stats across all three couriers.

        Args:
            phone_number: Bangladeshi phone number (e.g. '01712345678').

        Returns:
            dict with 'pathao', 'steadfast', 'redx' keys, each containing
            delivery stats or an error dict.
        """
        return {
            "steadfast": self._steadfast.check(phone_number),
            "pathao": self._pathao.check(phone_number),
            "redx": self._redx.check(phone_number),
        }

    def check_pathao(self, phone_number: str) -> dict:
        """Check a customer's delivery stats on Pathao only."""
        return self._pathao.check(phone_number)

    def check_steadfast(self, phone_number: str) -> dict:
        """Check a customer's delivery stats on Steadfast only."""
        return self._steadfast.check(phone_number)

    def check_redx(self, phone_number: str) -> dict:
        """Check a customer's delivery stats on RedX only."""
        return self._redx.check(phone_number)


def check(phone_number: str, config: dict | None = None) -> dict:
    """Convenience function to check all couriers in one call.

    Creates a new CourierFraudChecker instance and runs a check.
    For repeated checks, prefer creating a CourierFraudChecker instance directly.

    Args:
        phone_number: Bangladeshi phone number (e.g. '01712345678').
        config: Optional config dict. If omitted, reads from env vars.

    Returns:
        dict with 'pathao', 'steadfast', 'redx' keys.
    """
    return CourierFraudChecker(config=config).check(phone_number)
