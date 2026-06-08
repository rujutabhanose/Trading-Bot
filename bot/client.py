"""
client.py — low-level Binance Futures Testnet REST client.

Handles:
  - HMAC-SHA256 request signing
  - timestamp + recvWindow
  - structured logging of every request and response
  - mapping HTTP / Binance API errors to Python exceptions
"""

import hashlib
import hmac
import time
from typing import Any
from urllib.parse import urlencode

import requests

from .logging_config import setup_logger

TESTNET_BASE_URL = "https://testnet.binancefuture.com"
DEFAULT_RECV_WINDOW = 5000  # ms

logger = setup_logger("trading_bot.client")


class BinanceAPIError(Exception):
    """Raised when Binance returns a non-2xx status or an error body."""

    def __init__(self, code: int, message: str, http_status: int = 0):
        self.code = code
        self.message = message
        self.http_status = http_status
        super().__init__(f"Binance API error {code}: {message} (HTTP {http_status})")


class BinanceFuturesClient:
    """
    Thin wrapper around the Binance USDT-M Futures Testnet REST API.
    All signed endpoints are handled automatically.
    """

    def __init__(self, api_key: str, api_secret: str, base_url: str = TESTNET_BASE_URL):
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must both be non-empty strings.")
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )

    # ------------------------------------------------------------------ #
    # Internal helpers                                                     #
    # ------------------------------------------------------------------ #

    def _sign(self, params: dict) -> dict:
        """Append timestamp + signature to a params dict (mutates & returns it)."""
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = DEFAULT_RECV_WINDOW
        query = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(
        self, method: str, path: str, signed: bool = False, **kwargs
    ) -> Any:
        """
        Generic request dispatcher.

        Args:
            method:  HTTP verb (GET, POST, DELETE …)
            path:    Endpoint path starting with /
            signed:  Whether to append HMAC signature
            **kwargs: Passed directly to requests.Session.request()
                      (params=, data=, json=, etc.)
        """
        url = self.base_url + path

        # Merge params/data dicts and sign if required
        if signed:
            param_key = "params" if method.upper() == "GET" else "data"
            payload = kwargs.pop(param_key, {}) or {}
            payload = self._sign(payload)
            kwargs[param_key] = payload

        logger.debug("REQUEST  %s %s | payload=%s", method.upper(), path, kwargs)

        try:
            response = self.session.request(method, url, timeout=10, **kwargs)
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error reaching %s: %s", url, exc)
            raise ConnectionError(f"Cannot reach Binance testnet ({url}): {exc}") from exc
        except requests.exceptions.Timeout:
            logger.error("Request timed out: %s %s", method, url)
            raise TimeoutError(f"Request timed out: {method} {url}")

        logger.debug(
            "RESPONSE %s %s | status=%s body=%s",
            method.upper(),
            path,
            response.status_code,
            response.text[:500],
        )

        # Parse JSON body (Binance always returns JSON)
        try:
            body = response.json()
        except ValueError:
            body = {"msg": response.text, "code": -1}

        # Binance error body has {"code": <negative int>, "msg": "..."}
        if not response.ok or (isinstance(body, dict) and body.get("code", 0) < 0):
            code = body.get("code", response.status_code) if isinstance(body, dict) else response.status_code
            msg = body.get("msg", response.reason) if isinstance(body, dict) else response.reason
            logger.error("Binance API error | code=%s msg=%s", code, msg)
            raise BinanceAPIError(code=code, message=msg, http_status=response.status_code)

        return body

    # ------------------------------------------------------------------ #
    # Public endpoints                                                     #
    # ------------------------------------------------------------------ #

    def ping(self) -> dict:
        """Test connectivity."""
        return self._request("GET", "/fapi/v1/ping")

    def get_server_time(self) -> int:
        """Return Binance server time in ms."""
        data = self._request("GET", "/fapi/v1/time")
        return data["serverTime"]

    def get_exchange_info(self) -> dict:
        """Return exchange info (symbols, filters, etc.)."""
        return self._request("GET", "/fapi/v1/exchangeInfo")

    # ------------------------------------------------------------------ #
    # Account / order endpoints (signed)                                  #
    # ------------------------------------------------------------------ #

    def get_account(self) -> dict:
        """Return futures account info."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(self, **params) -> dict:
        """
        Place a new order. All parameters are passed as keyword args and
        forwarded to POST /fapi/v1/order.

        Required by Binance:
            symbol, side, type, quantity
        Additional for LIMIT:
            price, timeInForce (default GTC)
        Additional for STOP_MARKET:
            stopPrice
        """
        return self._request("POST", "/fapi/v1/order", signed=True, data=params)

    def get_order(self, symbol: str, order_id: int) -> dict:
        """Query status of an existing order."""
        return self._request(
            "GET",
            "/fapi/v1/order",
            signed=True,
            params={"symbol": symbol, "orderId": order_id},
        )

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        """Cancel an open order."""
        return self._request(
            "DELETE",
            "/fapi/v1/order",
            signed=True,
            data={"symbol": symbol, "orderId": order_id},
        )