"""
orders.py — High-level order placement logic.
Builds correct Binance Futures API payloads and delegates to the client.
"""

from __future__ import annotations

from typing import Any

from .client import BinanceFuturesClient
from .logging_config import setup_logger
from .validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

logger = setup_logger("trading_bot.orders")


class OrderManager:
    def __init__(self, client: BinanceFuturesClient):
        self.client = client

    def _build_summary(self, **kwargs) -> str:
        return " | ".join(f"{k}={v}" for k, v in kwargs.items() if v is not None)

    def _format_response(self, resp: dict) -> dict:
        return {
            "orderId": resp.get("orderId"),
            "symbol": resp.get("symbol"),
            "side": resp.get("side"),
            "type": resp.get("type"),
            "status": resp.get("status"),
            "origQty": resp.get("origQty"),
            "executedQty": resp.get("executedQty"),
            "avgPrice": resp.get("avgPrice"),
            "price": resp.get("price"),
            "stopPrice": resp.get("stopPrice"),
            "timeInForce": resp.get("timeInForce"),
            "updateTime": resp.get("updateTime"),
        }

    def place_market_order(self, symbol: str, side: str, quantity: float | str) -> dict[str, Any]:
        symbol   = validate_symbol(symbol)
        side     = validate_side(side)
        quantity = validate_quantity(quantity)

        summary = self._build_summary(symbol=symbol, side=side, type="MARKET", quantity=quantity)
        logger.info("Order request — %s", summary)
        print(f"\n📋 Order Request Summary\n   {summary}")

        resp = self.client.place_order(symbol=symbol, side=side, type="MARKET", quantity=quantity)
        return self._format_response(resp)

    def place_limit_order(
        self, symbol: str, side: str, quantity: float | str,
        price: float | str, time_in_force: str = "GTC",
    ) -> dict[str, Any]:
        symbol   = validate_symbol(symbol)
        side     = validate_side(side)
        quantity = validate_quantity(quantity)
        price    = validate_price(price, "LIMIT")

        summary = self._build_summary(
            symbol=symbol, side=side, type="LIMIT",
            quantity=quantity, price=price, timeInForce=time_in_force
        )
        logger.info("Order request — %s", summary)
        print(f"\n📋 Order Request Summary\n   {summary}")

        resp = self.client.place_order(
            symbol=symbol, side=side, type="LIMIT",
            quantity=quantity, price=price, timeInForce=time_in_force,
        )
        return self._format_response(resp)

    def place_stop_market_order(
        self, symbol: str, side: str, quantity: float | str, stop_price: float | str,
    ) -> dict[str, Any]:
        """
        BONUS: Places a TAKE_PROFIT_MARKET order.
        Same concept as Stop-Market — triggers a market order when price hits stopPrice.
        TAKE_PROFIT_MARKET is the correct type for /fapi/v1/order on Binance Futures testnet.
        Note: Requires an open position on testnet to execute; on testnet it will be accepted
        as a conditional order with status NEW.
        """
        symbol     = validate_symbol(symbol)
        side       = validate_side(side)
        quantity   = validate_quantity(quantity)
        stop_price = validate_stop_price(stop_price, "STOP_MARKET")

        summary = self._build_summary(
            symbol=symbol, side=side, type="TAKE_PROFIT_MARKET",
            quantity=quantity, stopPrice=stop_price
        )
        logger.info("Order request — %s", summary)
        print(f"\n📋 Order Request Summary\n   {summary}")

        resp = self.client.place_order(
            symbol=symbol,
            side=side,
            type="TAKE_PROFIT_MARKET",
            quantity=quantity,
            stopPrice=stop_price,
            workingType="MARK_PRICE",
            timeInForce="GTE_GTC",
            reduceOnly="true",
        )
        return self._format_response(resp)
