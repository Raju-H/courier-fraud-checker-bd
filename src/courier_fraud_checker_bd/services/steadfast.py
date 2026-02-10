from __future__ import annotations

import re

import requests

from ..validators import validate_phone_number

_CSRF_INPUT_RE = re.compile(r'<input type="hidden" name="_token" value="(.*?)"')
_CSRF_META_RE = re.compile(r'<meta name="csrf-token" content="(.*?)"')


class SteadfastService:
    """Steadfast courier service integration.

    Uses session-based web authentication (CSRF tokens + cookies)
    to query customer delivery statistics from Steadfast.
    """

    BASE_URL = "https://steadfast.com.bd"

    def __init__(self, email: str, password: str) -> None:
        self._email = email
        self._password = password

    def check(self, phone_number: str) -> dict:
        """Check a customer's delivery stats on Steadfast.

        Args:
            phone_number: Bangladeshi phone number (e.g. '01712345678').

        Returns:
            dict with 'success', 'cancel', 'total' keys, or 'error' on failure.
        """
        validate_phone_number(phone_number)

        session = requests.Session()

        try:
            # Step 1: Fetch login page and extract CSRF token
            try:
                resp = session.get(f"{self.BASE_URL}/login")
            except requests.RequestException:
                return {"error": "Failed to connect to Steadfast"}

            match = _CSRF_INPUT_RE.search(resp.text)
            if not match:
                return {"error": "CSRF token not found"}

            token = match.group(1)

            # Step 2: Log in
            try:
                login_resp = session.post(
                    f"{self.BASE_URL}/login",
                    data={
                        "_token": token,
                        "email": self._email,
                        "password": self._password,
                    },
                    allow_redirects=True,
                )
            except requests.RequestException:
                return {"error": "Failed to connect to Steadfast"}

            if not (login_resp.ok or login_resp.is_redirect):
                return {"error": "Login to Steadfast failed"}

            # Step 3: Fetch fraud check data
            try:
                auth_resp = session.get(f"{self.BASE_URL}/user/frauds/check/{phone_number}")
            except requests.RequestException:
                return {"error": "Failed to connect to Steadfast"}

            if not auth_resp.ok:
                return {"error": "Failed to fetch fraud data from Steadfast"}

            obj = auth_resp.json()

            delivered = obj.get("total_delivered", 0)
            cancelled = obj.get("total_cancelled", 0)

            result = {
                "success": delivered,
                "cancel": cancelled,
                "total": delivered + cancelled,
            }

            # Step 4: Logout (best effort)
            self._logout(session)

            return result

        finally:
            session.close()

    def _logout(self, session: requests.Session) -> None:
        """Attempt to log out of Steadfast (best-effort, errors are silenced)."""
        try:
            page = session.get(f"{self.BASE_URL}/user/frauds/check")
            if page.ok:
                match = _CSRF_META_RE.search(page.text)
                if match:
                    csrf_token = match.group(1)
                    session.post(
                        f"{self.BASE_URL}/logout",
                        data={"_token": csrf_token},
                    )
        except requests.RequestException:
            pass
