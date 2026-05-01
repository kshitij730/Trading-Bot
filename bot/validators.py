"""
validators.py — Input validation for CLI arguments.
Raises ValueError with clear messages on bad input.
"""

from __future__ import annotations

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}


def validate_symbol(symbol: str) -> str:
    s = symbol.strip().upper()
    if not s or not s.isalnum():
        raise ValueError(f"Invalid symbol '{symbol}'. Must be alphanumeric, e.g. BTCUSDT.")
    return s


def validate_side(side: str) -> str:
    s = side.strip().upper()
    if s not in VALID_SIDES:
        raise ValueError(f"Invalid side '{side}'. Must be one of: {', '.join(VALID_SIDES)}.")
    return s


def validate_order_type(order_type: str) -> str:
    t = order_type.strip().upper()
    if t not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. Must be one of: {', '.join(VALID_ORDER_TYPES)}."
        )
    return t


def validate_quantity(qty: str | float) -> float:
    try:
        q = float(qty)
    except (TypeError, ValueError):
        raise ValueError(f"Invalid quantity '{qty}'. Must be a positive number.")
    if q <= 0:
        raise ValueError(f"Quantity must be > 0. Got: {q}")
    return q


def validate_price(price: str | float | None, order_type: str) -> float | None:
    if order_type in {"LIMIT", "STOP_MARKET"}:
        if price is None:
            raise ValueError(f"Price is required for {order_type} orders.")
        try:
            p = float(price)
        except (TypeError, ValueError):
            raise ValueError(f"Invalid price '{price}'. Must be a positive number.")
        if p <= 0:
            raise ValueError(f"Price must be > 0. Got: {p}")
        return p
    return None


def validate_stop_price(stop_price: str | float | None, order_type: str) -> float | None:
    if order_type == "STOP_MARKET":
        if stop_price is None:
            raise ValueError("stop_price is required for STOP_MARKET orders.")
        try:
            sp = float(stop_price)
        except (TypeError, ValueError):
            raise ValueError(f"Invalid stop_price '{stop_price}'.")
        if sp <= 0:
            raise ValueError(f"stop_price must be > 0. Got: {sp}")
        return sp
    return None
