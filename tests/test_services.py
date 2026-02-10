"""Tests for individual courier services using mocked HTTP responses."""

import json
from unittest.mock import patch, MagicMock

import pytest

from courier_fraud_checker_bd.services.pathao import PathaoService
from courier_fraud_checker_bd.services.steadfast import SteadfastService
from courier_fraud_checker_bd.services.redx import RedxService
from courier_fraud_checker_bd.exceptions import ValidationError


class TestPathaoService:

    def _make_service(self):
        return PathaoService(username="test_user", password="test_pass")

    def test_invalid_phone_raises(self):
        svc = self._make_service()
        with pytest.raises(ValidationError):
            svc.check("invalid")

    @patch("courier_fraud_checker_bd.services.pathao.requests.post")
    def test_auth_failure_returns_error(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.ok = False
        mock_post.return_value = mock_resp

        svc = self._make_service()
        result = svc.check("01712345678")
        assert "error" in result

    @patch("courier_fraud_checker_bd.services.pathao.requests.post")
    def test_successful_check(self, mock_post):
        # First call: login
        login_resp = MagicMock()
        login_resp.ok = True
        login_resp.json.return_value = {"access_token": "tok123"}

        # Second call: stats
        stats_resp = MagicMock()
        stats_resp.ok = True
        stats_resp.json.return_value = {
            "data": {
                "customer": {
                    "successful_delivery": 10,
                    "total_delivery": 15,
                }
            }
        }

        mock_post.side_effect = [login_resp, stats_resp]

        svc = self._make_service()
        result = svc.check("01712345678")

        assert result == {"success": 10, "cancel": 5, "total": 15}


class TestSteadfastService:

    def _make_service(self):
        return SteadfastService(email="test@test.com", password="test_pass")

    def test_invalid_phone_raises(self):
        svc = self._make_service()
        with pytest.raises(ValidationError):
            svc.check("+8801712345678")

    @patch("courier_fraud_checker_bd.services.steadfast.requests.Session")
    def test_csrf_not_found_returns_error(self, mock_session_cls):
        session = MagicMock()
        mock_session_cls.return_value = session

        login_page = MagicMock()
        login_page.text = "<html>no csrf here</html>"
        session.get.return_value = login_page

        svc = self._make_service()
        result = svc.check("01712345678")
        assert result == {"error": "CSRF token not found"}

    @patch("courier_fraud_checker_bd.services.steadfast.requests.Session")
    def test_successful_check(self, mock_session_cls):
        session = MagicMock()
        mock_session_cls.return_value = session

        # Step 1: login page with CSRF
        login_page = MagicMock()
        login_page.text = '<input type="hidden" name="_token" value="csrf123">'
        login_page.ok = True

        # Step 2: login POST
        login_resp = MagicMock()
        login_resp.ok = True
        login_resp.is_redirect = False

        # Step 3: fraud check
        fraud_resp = MagicMock()
        fraud_resp.ok = True
        fraud_resp.json.return_value = {"total_delivered": 20, "total_cancelled": 3}

        # Step 4: logout page
        logout_page = MagicMock()
        logout_page.ok = True
        logout_page.text = '<meta name="csrf-token" content="logoutcsrf">'

        # Logout POST
        logout_resp = MagicMock()

        session.get.side_effect = [login_page, fraud_resp, logout_page]
        session.post.side_effect = [login_resp, logout_resp]

        svc = self._make_service()
        result = svc.check("01712345678")

        assert result == {"success": 20, "cancel": 3, "total": 23}


class TestRedxService:

    def _make_service(self):
        return RedxService(phone="01712345678", password="test_pass")

    def test_invalid_phone_on_init(self):
        with pytest.raises(ValidationError):
            RedxService(phone="invalid", password="pass")

    def test_invalid_query_phone_raises(self):
        svc = self._make_service()
        with pytest.raises(ValidationError):
            svc.check("bad_number")

    @patch("courier_fraud_checker_bd.services.redx.requests.post")
    def test_login_failure_returns_error(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.ok = False
        mock_post.return_value = mock_resp

        svc = self._make_service()
        result = svc.check("01812345678")
        assert "error" in result

    @patch("courier_fraud_checker_bd.services.redx.requests.get")
    @patch("courier_fraud_checker_bd.services.redx.requests.post")
    def test_successful_check(self, mock_post, mock_get):
        # Login
        login_resp = MagicMock()
        login_resp.ok = True
        login_resp.json.return_value = {"data": {"accessToken": "redx_tok"}}
        mock_post.return_value = login_resp

        # Stats
        stats_resp = MagicMock()
        stats_resp.ok = True
        stats_resp.json.return_value = {
            "data": {"deliveredParcels": 7, "totalParcels": 10}
        }
        mock_get.return_value = stats_resp

        svc = self._make_service()
        result = svc.check("01812345678")

        assert result == {"success": 7, "cancel": 3, "total": 10}

    @patch("courier_fraud_checker_bd.services.redx.requests.get")
    @patch("courier_fraud_checker_bd.services.redx.requests.post")
    def test_401_clears_cache(self, mock_post, mock_get):
        # Login
        login_resp = MagicMock()
        login_resp.ok = True
        login_resp.json.return_value = {"data": {"accessToken": "redx_tok"}}
        mock_post.return_value = login_resp

        # 401 response
        stats_resp = MagicMock()
        stats_resp.ok = False
        stats_resp.status_code = 401
        mock_get.return_value = stats_resp

        svc = self._make_service()
        result = svc.check("01812345678")

        assert result["error"] == "Access token expired or invalid. Please retry."
        assert svc._token_cache == {}
