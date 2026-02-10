from __future__ import annotations

import requests

from ..validators import validate_phone_number


class PathaoService:
    """Pathao courier service integration.

    Authenticates with the Pathao merchant API and retrieves
    customer delivery statistics for fraud analysis.
    """

    BASE_URL = "https://merchant.pathao.com/api/v1"

    def __init__(self, username: str, password: str) -> None:
        self._username = username
        self._password = password

    def check(self, phone_number: str) -> dict:
        """Check a customer's delivery stats on Pathao.

        Args:
            phone_number: Bangladeshi phone number (e.g. '01712345678').

        Returns:
            dict with 'success', 'cancel', 'total' keys, or 'error' on failure.
        """
        validate_phone_number(phone_number)

        # Step 1: Authenticate
        try:
            resp = requests.post(
                f"{self.BASE_URL}/login",
                json={"username": self._username, "password": self._password},
            )
        except requests.RequestException:
            return {"error": "Failed to connect to Pathao"}

        if not resp.ok:
            return {"error": "Failed to authenticate with Pathao"}

        data = resp.json()
        access_token = (data.get("access_token") or "").strip()

        if not access_token:
            return {"error": "No access token received from Pathao"}

        # Step 2: Fetch customer delivery stats
        try:
            resp_auth = requests.post(
                f"{self.BASE_URL}/user/success",
                json={"phone": phone_number},
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {access_token}",
                },
            )
        except requests.RequestException:
            return {"error": "Failed to connect to Pathao"}

        if not resp_auth.ok:
            return {"error": "Failed to retrieve customer data", "status": resp_auth.status_code}

        obj = resp_auth.json()
        customer = obj.get("data", {}).get("customer", {})
        successful = customer.get("successful_delivery", 0)
        total = customer.get("total_delivery", 0)

        return {
            "success": successful,
            "cancel": total - successful,
            "total": total,
        }
