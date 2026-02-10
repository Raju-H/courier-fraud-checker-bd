from __future__ import annotations

import time

import requests

from ..validators import validate_phone_number

_CACHE_TTL_SECONDS = 50 * 60  # 50 minutes


class RedxService:
    """RedX courier service integration.

    Authenticates with the RedX API and retrieves customer
    delivery statistics. Caches the access token for 50 minutes.
    """

    LOGIN_URL = "https://api.redx.com.bd/v4/auth/login"
    STATS_URL = "https://redx.com.bd/api/redx_se/admin/parcel/customer-success-return-rate"

    _DEFAULT_HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "Accept": "application/json, text/plain, */*",
    }

    def __init__(self, phone: str, password: str) -> None:
        validate_phone_number(phone)
        self._phone = phone
        self._password = password
        self._token_cache: dict = {}  # {"token": str, "expires_at": float}

    def _get_access_token(self) -> str | None:
        """Get a cached or fresh access token from RedX."""
        cached = self._token_cache
        if cached.get("token") and time.time() < cached.get("expires_at", 0):
            return cached["token"]

        try:
            resp = requests.post(
                self.LOGIN_URL,
                json={
                    "phone": "88" + self._phone,
                    "password": self._password,
                },
                headers=self._DEFAULT_HEADERS,
            )
        except requests.RequestException:
            return None

        if not resp.ok:
            return None

        token = resp.json().get("data", {}).get("accessToken")
        if token:
            self._token_cache = {
                "token": token,
                "expires_at": time.time() + _CACHE_TTL_SECONDS,
            }

        return token

    def _clear_token_cache(self) -> None:
        self._token_cache = {}

    def check(self, phone_number: str) -> dict:
        """Check a customer's delivery stats on RedX.

        Args:
            phone_number: Bangladeshi phone number (e.g. '01712345678').

        Returns:
            dict with 'success', 'cancel', 'total' keys, or 'error' on failure.
        """
        validate_phone_number(phone_number)

        access_token = self._get_access_token()
        if not access_token:
            return {"error": "Login failed or unable to get access token"}

        try:
            resp = requests.get(
                self.STATS_URL,
                params={"phoneNumber": "88" + phone_number},
                headers={
                    **self._DEFAULT_HEADERS,
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {access_token}",
                },
            )
        except requests.RequestException:
            return {"error": "Failed to connect to RedX"}

        if resp.ok:
            obj = resp.json()
            data = obj.get("data", {})
            delivered = int(data.get("deliveredParcels", 0))
            total = int(data.get("totalParcels", 0))

            return {
                "success": delivered,
                "cancel": total - delivered,
                "total": total,
            }

        if resp.status_code == 401:
            self._clear_token_cache()
            return {"error": "Access token expired or invalid. Please retry.", "status": 401}

        return {
            "success": "Threshold hit, wait a minute",
            "cancel": "Threshold hit, wait a minute",
            "total": "Threshold hit, wait a minute",
        }
