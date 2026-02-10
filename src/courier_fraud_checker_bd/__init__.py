"""Courier Fraud Checker BD - Detect fraudulent orders across Bangladeshi courier services."""

from __future__ import annotations

from .config import load_config, validate_config
from .exceptions import ConfigurationError, ValidationError
from .services.pathao import PathaoService
# from .services.redx import RedxService  # Disabled: RedX now requires OTP verification
from .services.steadfast import SteadfastService

__version__ = "1.0.0"
__all__ = [
    "CourierFraudChecker",
    "check",
    "PathaoService",
    "SteadfastService",
    # "RedxService",  # Disabled: RedX now requires OTP verification
    "ConfigurationError",
    "ValidationError",
]


class CourierFraudChecker:
    """Main entry point for checking customer fraud across couriers.

    Usage::

        checker = CourierFraudChecker()  # reads credentials from env vars
        result = checker.check("01712345678")

        # Or with explicit config:
        checker = CourierFraudChecker(config={
            "pathao": {"user": "...", "password": "..."},
            "steadfast": {"user": "...", "password": "..."},
        })

    Note:
        RedX integration is temporarily disabled because RedX now requires
        OTP verification for login, which cannot be automated.
    """

    def __init__(self, config: dict | None = None) -> None:
        self._config = load_config(config)

        validate_config(self._config, "pathao")
        validate_config(self._config, "steadfast")
        # RedX disabled: now requires OTP verification
        # validate_config(self._config, "redx")

        self._pathao = PathaoService(
            username=self._config["pathao"]["user"],
            password=self._config["pathao"]["password"],
        )
        self._steadfast = SteadfastService(
            email=self._config["steadfast"]["user"],
            password=self._config["steadfast"]["password"],
        )
        # RedX disabled: now requires OTP verification
        # self._redx = RedxService(
        #     phone=self._config["redx"]["phone"],
        #     password=self._config["redx"]["password"],
        # )

    def check(self, phone_number: str) -> dict:
        """Check a customer's delivery stats across active couriers.

        Args:
            phone_number: Bangladeshi phone number (e.g. '01712345678').

        Returns:
            dict with 'pathao', 'steadfast' keys, each containing
            delivery stats or an error dict.
        """
        return {
            "steadfast": self._steadfast.check(phone_number),
            "pathao": self._pathao.check(phone_number),
            # "redx": self._redx.check(phone_number),  # Disabled: OTP required
        }

    def check_pathao(self, phone_number: str) -> dict:
        """Check a customer's delivery stats on Pathao only."""
        return self._pathao.check(phone_number)

    def check_steadfast(self, phone_number: str) -> dict:
        """Check a customer's delivery stats on Steadfast only."""
        return self._steadfast.check(phone_number)

    # def check_redx(self, phone_number: str) -> dict:
    #     """Check a customer's delivery stats on RedX only."""
    #     return self._redx.check(phone_number)


def check(phone_number: str, config: dict | None = None) -> dict:
    """Convenience function to check all active couriers in one call.

    Creates a new CourierFraudChecker instance and runs a check.
    For repeated checks, prefer creating a CourierFraudChecker instance directly.

    Args:
        phone_number: Bangladeshi phone number (e.g. '01712345678').
        config: Optional config dict. If omitted, reads from env vars.

    Returns:
        dict with 'pathao', 'steadfast' keys.
    """
    return CourierFraudChecker(config=config).check(phone_number)
