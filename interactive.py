#!/usr/bin/env python3
"""
interactive.py — Enhanced interactive CLI for the Binance Futures Trading Bot.
Bonus: Rich menus, guided prompts, inline validation, colored output.

Run:
  python interactive.py
"""

from __future__ import annotations

import os
import sys
import time

import requests

from bot import BinanceClientError, BinanceFuturesClient, OrderManager, setup_logger
from bot.validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

logger = setup_logger("trading_bot.interactive")

# ── ANSI colors ────────────────────────────────────────────────────────────────
R  = "\033[0m"
B  = "\033[1m"
DIM = "\033[2m"
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
BLUE   = "\033[94m"
MAGENTA = "\033[95m"
WHITE  = "\033[97m"

def c(text: str, color: str) -> str:
    return f"{color}{text}{R}"

# ── Helpers ────────────────────────────────────────────────────────────────────

def clear():
    os.system("cls" if os.name == "nt" else "clear")

def rule(char="─", width=56):
    print(c(char * width, DIM))

def header():
    clear()
    print()
    print(c("  ╔══════════════════════════════════════════════════╗", CYAN))
    print(c("  ║", CYAN) + c("     ⚡ BINANCE FUTURES TESTNET TRADING BOT ⚡    ", WHITE + B) + c("║", CYAN))
    print(c("  ║", CYAN) + c("              USDT-M Perpetuals                   ", DIM) + c("║", CYAN))
    print(c("  ╚══════════════════════════════════════════════════╝", CYAN))
    print()

def success(msg: str):
    print(f"\n  {c('✅', GREEN)} {c(msg, GREEN)}")

def error(msg: str):
    print(f"\n  {c('✖', RED)} {c(msg, RED)}")

def info(msg: str):
    print(f"  {c('ℹ', CYAN)} {msg}")

def prompt(label: str, hint: str = "") -> str:
    hint_str = f" {c(f'({hint})', DIM)}" if hint else ""
    return input(f"  {c('›', YELLOW)} {c(label, WHITE)}{hint_str}: ").strip()

def validated_prompt(label: str, validator, hint: str = "") -> str:
    while True:
        val = prompt(label, hint)
        try:
            return validator(val)
        except ValueError as e:
            error(str(e))

def menu(title: str, options: list[tuple[str, str]]) -> str:
    """Show a numbered menu, return selected key."""
    print(f"\n  {c(title, CYAN + B)}")
    rule()
    for key, desc in options:
        print(f"    {c(key, YELLOW + B)}  {desc}")
    rule()
    keys = [k for k, _ in options]
    while True:
        choice = prompt("Select option").upper()
        if choice in keys:
            return choice
        error(f"Invalid choice. Enter one of: {', '.join(keys)}")

def spinner(msg: str, duration: float = 1.0):
    frames = ["⠋","⠙","⠹","⠸","⠼","⠴","⠦","⠧","⠇","⠏"]
    end = time.time() + duration
    i = 0
    while time.time() < end:
        print(f"\r  {c(frames[i % len(frames)], CYAN)} {msg}", end="", flush=True)
        time.sleep(0.08)
        i += 1
    print("\r" + " " * 60 + "\r", end="")

def print_order_response(resp: dict):
    print()
    rule("═")
    print(c("  ORDER CONFIRMATION", GREEN + B))
    rule("═")
    fields = [
        ("Order ID",     resp.get("orderId")),
        ("Symbol",       resp.get("symbol")),
        ("Side",         resp.get("side")),
        ("Type",         resp.get("type")),
        ("Status",       resp.get("status")),
        ("Quantity",     resp.get("origQty")),
        ("Executed Qty", resp.get("executedQty")),
        ("Avg Price",    resp.get("avgPrice")),
        ("Limit Price",  resp.get("price") if resp.get("price") not in (None, "0") else None),
        ("Stop Price",   resp.get("stopPrice") if resp.get("stopPrice") not in (None, "0") else None),
        ("Time-In-Force",resp.get("timeInForce")),
    ]
    for label, val in fields:
        if val is not None:
            status_color = GREEN if str(val) in ("FILLED", "NEW") else WHITE
            print(f"  {c(label + ':', DIM):<28} {c(str(val), status_color)}")
    rule("═")

# ── Order flows ────────────────────────────────────────────────────────────────

def flow_market(manager: OrderManager):
    header()
    print(c("  PLACE MARKET ORDER", MAGENTA + B))
    rule()
    symbol   = validated_prompt("Symbol", validate_symbol, "e.g. BTCUSDT")
    side     = validated_prompt("Side", validate_side, "BUY / SELL")
    quantity = validated_prompt("Quantity", validate_quantity, "e.g. 0.001")
    print()
    info(f"Submitting MARKET {side} {quantity} {symbol} ...")
    spinner("Sending order to Binance Testnet...", 1.2)
    resp = manager.place_market_order(symbol=symbol, side=side, quantity=quantity)
    print_order_response(resp)

def flow_limit(manager: OrderManager):
    header()
    print(c("  PLACE LIMIT ORDER", MAGENTA + B))
    rule()
    symbol   = validated_prompt("Symbol", validate_symbol, "e.g. BTCUSDT")
    side     = validated_prompt("Side", validate_side, "BUY / SELL")
    quantity = validated_prompt("Quantity", validate_quantity, "e.g. 0.001")
    price    = validated_prompt("Limit Price", lambda p: validate_price(p, "LIMIT"), "e.g. 98000")

    tif_choice = menu("Time-In-Force", [
        ("1", "GTC  — Good Till Cancelled (default)"),
        ("2", "IOC  — Immediate or Cancel"),
        ("3", "FOK  — Fill or Kill"),
    ])
    tif_map = {"1": "GTC", "2": "IOC", "3": "FOK"}
    tif = tif_map[tif_choice]

    print()
    info(f"Submitting LIMIT {side} {quantity} {symbol} @ {price} [{tif}] ...")
    spinner("Sending order to Binance Testnet...", 1.2)
    resp = manager.place_limit_order(symbol=symbol, side=side, quantity=quantity, price=price, time_in_force=tif)
    print_order_response(resp)

def flow_stop(manager: OrderManager):
    header()
    print(c("  PLACE STOP-MARKET ORDER", MAGENTA + B))
    rule()
    info("Stop-Market: triggers a market order when price hits your stop price.")
    print()
    symbol     = validated_prompt("Symbol", validate_symbol, "e.g. BTCUSDT")
    side       = validated_prompt("Side", validate_side, "BUY / SELL")
    quantity   = validated_prompt("Quantity", validate_quantity, "e.g. 0.001")
    stop_price = validated_prompt("Stop Price", lambda p: validate_stop_price(p, "STOP_MARKET"), "e.g. 60000")
    print()
    info(f"Submitting STOP_MARKET {side} {quantity} {symbol} @ stop={stop_price} ...")
    spinner("Sending order to Binance Testnet...", 1.2)
    resp = manager.place_stop_market_order(symbol=symbol, side=side, quantity=quantity, stop_price=stop_price)
    print_order_response(resp)

def flow_account(client: BinanceFuturesClient):
    header()
    print(c("  ACCOUNT BALANCES", MAGENTA + B))
    rule()
    spinner("Fetching account data...", 1.0)
    acc = client.get_account()
    assets = [a for a in acc.get("assets", []) if float(a.get("walletBalance", 0)) > 0]
    if not assets:
        info("No funded assets found on testnet.")
        return
    print(f"\n  {'Asset':<10} {'Wallet Balance':<22} {'Unrealized PnL'}")
    rule()
    for a in assets:
        pnl = float(a.get("unrealizedProfit", 0))
        pnl_color = GREEN if pnl >= 0 else RED
        print(f"  {c(a['asset'], WHITE + B):<10} {a['walletBalance']:<22} {c(str(pnl), pnl_color)}")
    rule()

# ── Credential setup ───────────────────────────────────────────────────────────

def get_credentials() -> tuple[str, str]:
    api_key    = os.getenv("BINANCE_API_KEY", "")
    api_secret = os.getenv("BINANCE_API_SECRET", "")
    if api_key and api_secret:
        return api_key, api_secret

    header()
    print(c("  API CREDENTIALS SETUP", YELLOW + B))
    rule()
    info("Credentials not found in environment. Enter them below.")
    info("They will only be used for this session.\n")
    api_key    = prompt("API Key")
    api_secret = prompt("API Secret")
    if not api_key or not api_secret:
        error("Both API Key and Secret are required.")
        sys.exit(1)
    return api_key, api_secret

# ── Main loop ──────────────────────────────────────────────────────────────────

def main():
    api_key, api_secret = get_credentials()

    try:
        client  = BinanceFuturesClient(api_key=api_key, api_secret=api_secret)
        manager = OrderManager(client)
    except ValueError as e:
        error(str(e))
        sys.exit(1)

    while True:
        header()
        choice = menu("MAIN MENU — Select an action", [
            ("1", "Place  MARKET  order"),
            ("2", "Place  LIMIT   order"),
            ("3", "Place  STOP-MARKET  order  (bonus)"),
            ("4", "View   Account  balances"),
            ("Q", "Quit"),
        ])

        try:
            if choice == "1":
                flow_market(manager)
            elif choice == "2":
                flow_limit(manager)
            elif choice == "3":
                flow_stop(manager)
            elif choice == "4":
                flow_account(client)
            elif choice == "Q":
                print(f"\n  {c('Goodbye. Trade safe! 👋', CYAN)}\n")
                break

        except BinanceClientError as e:
            error(f"Binance API error [{e.code}]: {e.msg}")
            logger.error("Binance API error %s: %s", e.code, e.msg)
        except requests.exceptions.ConnectionError:
            error("Network error: could not reach Binance Testnet.")
            logger.error("Connection error")
        except requests.exceptions.Timeout:
            error("Request timed out. Please retry.")
            logger.error("Request timeout")
        except ValueError as e:
            error(str(e))
            logger.error("Validation: %s", e)
        except KeyboardInterrupt:
            print(f"\n\n  {c('Interrupted. Returning to menu...', DIM)}")
            continue

        input(f"\n  {c('Press Enter to continue...', DIM)}")


if __name__ == "__main__":
    main()
