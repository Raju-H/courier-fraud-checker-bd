import pytest

from courier_fraud_checker_bd.validators import validate_phone_number
from courier_fraud_checker_bd.exceptions import ValidationError


class TestValidatePhoneNumber:
    """Tests for Bangladeshi phone number validation."""

    def test_valid_numbers(self):
        """Valid 11-digit numbers starting with 01[3-9] should pass."""
        valid = [
            "01312345678",
            "01412345678",
            "01512345678",
            "01612345678",
            "01712345678",
            "01812345678",
            "01912345678",
        ]
        for number in valid:
            validate_phone_number(number)  # Should not raise

    def test_invalid_prefix_012(self):
        with pytest.raises(ValidationError):
            validate_phone_number("01212345678")

    def test_invalid_prefix_010(self):
        with pytest.raises(ValidationError):
            validate_phone_number("01012345678")

    def test_invalid_prefix_011(self):
        with pytest.raises(ValidationError):
            validate_phone_number("01112345678")

    def test_with_country_code(self):
        """Numbers with +88 prefix should be rejected."""
        with pytest.raises(ValidationError):
            validate_phone_number("+8801712345678")

    def test_with_88_prefix(self):
        with pytest.raises(ValidationError):
            validate_phone_number("8801712345678")

    def test_too_short(self):
        with pytest.raises(ValidationError):
            validate_phone_number("0171234567")

    def test_too_long(self):
        with pytest.raises(ValidationError):
            validate_phone_number("017123456789")

    def test_empty_string(self):
        with pytest.raises(ValidationError):
            validate_phone_number("")

    def test_non_numeric(self):
        with pytest.raises(ValidationError):
            validate_phone_number("0171234abcd")

    def test_starts_with_02(self):
        with pytest.raises(ValidationError):
            validate_phone_number("02712345678")
