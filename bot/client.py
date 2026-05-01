"""
client.py — Low-level Binance Futures Testnet API client.
Handles authentication (HMAC-SHA256), request signing, and raw HTTP calls.
"""

from __future__ import annotations

import hashlib
import hmac
import time
import urllib.parse
from typing import Any

import requests

from .logging_config import setup_logger

BASE_URL = "https://testnet.binancefuture.com"
logger = setup_logger("trading_bot.client")


class BinanceClientError(Exception):
    """Raised for API-level errors returned by Binance."""

    def __init__(self, code: int, msg: str):
        self.code = code
        self.msg = msg
        super().__init__(f"Binance API error {code}: {msg}")


class BinanceFuturesClient:
    def __init__(self, api_key: str, api_secret: str, timeout: int = 10):
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")
        self.api_key = api_key
        self.api_secret = api_secret
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.info("BinanceFuturesClient initialised (base=%s)", BASE_URL)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _timestamp(self) -> int:
        return int(time.time() * 1000)

    def _sign(self, params: dict) -> dict:
        query = urllib.parse.urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(self, method: str, path: str, signed: bool = False, **kwargs) -> Any:
        url = BASE_URL + path
        params = kwargs.pop("params", {}) or {}
        data = kwargs.pop("data", {}) or {}

        if signed:
            params["timestamp"] = self._timestamp()
            params["recvWindow"] = 5000
            # For POST, sign the merged params+data payload
            payload = {**params, **data}
            payload = self._sign(payload)
            if method.upper() == "GET":
                params = payload
                data = {}
            else:
                data = payload
                params = {}

        logger.debug("→ %s %s | params=%s | data=%s", method.upper(), url, params, data)
        try:
            resp = self.session.request(
                method,
                url,
                params=params if params else None,
                data=data if data else None,
                timeout=self.timeout,
                **kwargs,
            )
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error: %s", exc)
            raise
        except requests.exceptions.Timeout:
            logger.error("Request timed out: %s %s", method, url)
            raise

        logger.debug("← %s %s | status=%s | body=%s", method.upper(), url, resp.status_code, resp.text[:500])

        try:
            body = resp.json()
        except ValueError:
            resp.raise_for_status()
            return resp.text

        if isinstance(body, dict) and "code" in body and body["code"] != 200:
            raise BinanceClientError(body["code"], body.get("msg", "Unknown error"))

        resp.raise_for_status()
        return body

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def get_server_time(self) -> dict:
        return self._request("GET", "/fapi/v1/time")

    def get_exchange_info(self, symbol: str | None = None) -> dict:
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v1/exchangeInfo", params=params)

    def get_account(self) -> dict:
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(self, **order_params) -> dict:
        """
        Place a futures order. order_params are passed directly to the API.
        Required keys: symbol, side, type, quantity
        Optional keys: price, timeInForce, stopPrice, etc.
        """
        logger.info("Placing order: %s", order_params)
        result = self._request("POST", "/fapi/v1/order", signed=True, data=order_params)
        logger.info("Order placed successfully: orderId=%s status=%s", result.get("orderId"), result.get("status"))
        return result

    def get_order(self, symbol: str, order_id: int) -> dict:
        return self._request(
            "GET", "/fapi/v1/order", signed=True,
            params={"symbol": symbol, "orderId": order_id}
        )

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        return self._request(
            "DELETE", "/fapi/v1/order", signed=True,
            data={"symbol": symbol, "orderId": order_id}
        )
