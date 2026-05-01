#!/usr/bin/env python3
"""
cli.py — CLI entry point for the Binance Futures Testnet Trading Bot.

Usage examples:
  python cli.py --api-key KEY --api-secret SECRET place-market --symbol BTCUSDT --side BUY --quantity 0.001
  python cli.py --api-key KEY --api-secret SECRET place-limit  --symbol BTCUSDT --side SELL --quantity 0.001 --price 70000
  python cli.py --api-key KEY --api-secret SECRET place-stop   --symbol BTCUSDT --side SELL --quantity 0.001 --stop-price 60000

  # Or set env vars BINANCE_API_KEY and BINANCE_API_SECRET and omit --api-key/--api-secret
"""

from __future__ import annotations

import argparse
import json
import os
import sys

import requests

from bot import BinanceClientError, BinanceFuturesClient, OrderManager, setup_logger

logger = setup_logger("trading_bot.cli")


# ──────────────────────────────────────────────────────────────────────────────
# Formatting helpers
# ──────────────────────────────────────────────────────────────────────────────

def _print_response(resp: dict) -> None:
    print("\n✅ Order placed successfully!")
    print("─" * 40)
    for key, val in resp.items():
        if val is not None:
            print(f"   {key:<15} {val}")
    print("─" * 40)


def _print_error(msg: str) -> None:
    print(f"\n❌ Error: {msg}", file=sys.stderr)


# ──────────────────────────────────────────────────────────────────────────────
# Subcommand handlers
# ──────────────────────────────────────────────────────────────────────────────

def cmd_place_market(args: argparse.Namespace, manager: OrderManager) -> None:
    resp = manager.place_market_order(
        symbol=args.symbol,
        side=args.side,
        quantity=args.quantity,
    )
    _print_response(resp)


def cmd_place_limit(args: argparse.Namespace, manager: OrderManager) -> None:
    if args.price is None:
        _print_error("--price is required for LIMIT orders.")
        sys.exit(1)
    resp = manager.place_limit_order(
        symbol=args.symbol,
        side=args.side,
        quantity=args.quantity,
        price=args.price,
        time_in_force=args.time_in_force,
    )
    _print_response(resp)


def cmd_place_stop(args: argparse.Namespace, manager: OrderManager) -> None:
    if args.stop_price is None:
        _print_error("--stop-price is required for STOP_MARKET orders.")
        sys.exit(1)
    resp = manager.place_stop_market_order(
        symbol=args.symbol,
        side=args.side,
        quantity=args.quantity,
        stop_price=args.stop_price,
    )
    _print_response(resp)


def cmd_account(args: argparse.Namespace, client: BinanceFuturesClient) -> None:
    acc = client.get_account()
    assets = [a for a in acc.get("assets", []) if float(a.get("walletBalance", 0)) > 0]
    print("\n📊 Account Balances (non-zero)")
    print("─" * 40)
    for a in assets:
        print(f"   {a['asset']:<10} walletBalance={a['walletBalance']}  unrealizedProfit={a['unrealizedProfit']}")
    if not assets:
        print("   (no funded assets found)")
    print("─" * 40)


# ──────────────────────────────────────────────────────────────────────────────
# Argument parser
# ──────────────────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet Trading Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Place a MARKET BUY:
    python cli.py place-market --symbol BTCUSDT --side BUY --quantity 0.001

  Place a LIMIT SELL:
    python cli.py place-limit --symbol BTCUSDT --side SELL --quantity 0.001 --price 70000

  Place a STOP_MARKET SELL:
    python cli.py place-stop --symbol BTCUSDT --side SELL --quantity 0.001 --stop-price 60000

  Check account balances:
    python cli.py account

Set env vars to avoid passing credentials every time:
  export BINANCE_API_KEY=your_key
  export BINANCE_API_SECRET=your_secret
""",
    )

    # Global credential args
    parser.add_argument(
        "--api-key",
        default=os.getenv("BINANCE_API_KEY"),
        help="Binance API key (or set BINANCE_API_KEY env var)",
    )
    parser.add_argument(
        "--api-secret",
        default=os.getenv("BINANCE_API_SECRET"),
        help="Binance API secret (or set BINANCE_API_SECRET env var)",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # ── place-market ──────────────────────────────────────────────────
    mp = subparsers.add_parser("place-market", help="Place a MARKET order")
    mp.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    mp.add_argument("--side", required=True, choices=["BUY", "SELL"], help="BUY or SELL")
    mp.add_argument("--quantity", required=True, type=float, help="Order quantity")

    # ── place-limit ───────────────────────────────────────────────────
    lp = subparsers.add_parser("place-limit", help="Place a LIMIT order")
    lp.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    lp.add_argument("--side", required=True, choices=["BUY", "SELL"], help="BUY or SELL")
    lp.add_argument("--quantity", required=True, type=float, help="Order quantity")
    lp.add_argument("--price", required=True, type=float, help="Limit price")
    lp.add_argument(
        "--time-in-force", default="GTC",
        choices=["GTC", "IOC", "FOK"],
        help="Time in force (default: GTC)",
    )

    # ── place-stop (BONUS) ────────────────────────────────────────────
    sp = subparsers.add_parser("place-stop", help="Place a TAKE_PROFIT_MARKET order (bonus)")
    sp.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    sp.add_argument("--side", required=True, choices=["BUY", "SELL"], help="BUY or SELL")
    sp.add_argument("--quantity", required=True, type=float, help="Order quantity")
    sp.add_argument("--stop-price", required=True, type=float, dest="stop_price", help="Trigger price")

    # ── account ───────────────────────────────────────────────────────
    subparsers.add_parser("account", help="Show account balances")

    return parser


# ──────────────────────────────────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # Validate credentials
    if not args.api_key or not args.api_secret:
        _print_error(
            "API credentials missing. Pass --api-key and --api-secret, "
            "or set BINANCE_API_KEY and BINANCE_API_SECRET environment variables."
        )
        sys.exit(1)

    try:
        client = BinanceFuturesClient(api_key=args.api_key, api_secret=args.api_secret)
        manager = OrderManager(client)

        if args.command == "place-market":
            cmd_place_market(args, manager)
        elif args.command == "place-limit":
            cmd_place_limit(args, manager)
        elif args.command == "place-stop":
            cmd_place_stop(args, manager)
        elif args.command == "account":
            cmd_account(args, client)

    except ValueError as exc:
        logger.error("Validation error: %s", exc)
        _print_error(str(exc))
        sys.exit(1)
    except BinanceClientError as exc:
        logger.error("Binance API error %s: %s", exc.code, exc.msg)
        _print_error(f"Binance API error [{exc.code}]: {exc.msg}")
        sys.exit(1)
    except requests.exceptions.ConnectionError:
        logger.error("Connection failed — is the testnet reachable?")
        _print_error("Network error: could not connect to Binance Futures Testnet.")
        sys.exit(1)
    except requests.exceptions.Timeout:
        logger.error("Request timed out.")
        _print_error("Request timed out. Please retry.")
        sys.exit(1)
    except Exception as exc:
        logger.exception("Unexpected error: %s", exc)
        _print_error(f"Unexpected error: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
