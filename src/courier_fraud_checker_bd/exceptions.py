class ConfigurationError(Exception):
    """Raised when required configuration values are missing or empty."""


class ValidationError(Exception):
    """Raised when input validation fails (e.g. invalid phone number)."""
