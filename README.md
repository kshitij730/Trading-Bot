# 🤖 Binance Futures Testnet Trading Bot

A clean, production-structured Python CLI trading bot for Binance Futures Testnet (USDT-M). Supports Market, Limit, and Stop-Market orders with full logging, validation, and error handling.

---

## 📁 Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Package exports
│   ├── client.py            # Binance REST API client (auth, signing, HTTP)
│   ├── orders.py            # Order placement logic
│   ├── validators.py        # Input validation
│   └── logging_config.py   # Rotating file + console logging setup
├── logs/
│   └── trading_bot.log      # Auto-generated log file
├── cli.py                   # CLI entry point (argparse)
├── requirements.txt
└── README.md
```

---

## ⚙️ Setup

### 1. Get Testnet API Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in (GitHub OAuth) → click **API Key** tab
3. Copy your **API Key** and **API Secret**

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

No external libraries beyond `requests` — zero bloat.

### 3. Set Credentials (recommended)

```bash
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"
```

Or pass them inline with `--api-key` / `--api-secret` flags on every command.

---

## 🚀 How to Run

### Place a MARKET order

```bash
# BUY 0.001 BTC at market price
python cli.py place-market --symbol BTCUSDT --side BUY --quantity 0.001

# SELL 0.01 ETH at market price
python cli.py place-market --symbol ETHUSDT --side SELL --quantity 0.01
```

### Place a LIMIT order

```bash
# SELL 0.001 BTC when price reaches 98000 USDT
python cli.py place-limit --symbol BTCUSDT --side SELL --quantity 0.001 --price 98000

# BUY 0.001 BTC with IOC time-in-force
python cli.py place-limit --symbol BTCUSDT --side BUY --quantity 0.001 --price 94000 --time-in-force IOC
```

### Place a STOP_MARKET order *(bonus)*

```bash
# Trigger a SELL if ETHUSDT drops to 3200
python cli.py place-stop --symbol ETHUSDT --side SELL --quantity 0.01 --stop-price 3200
```

### Check Account Balances

```bash
python cli.py account
```

### Inline credentials (if env vars not set)

```bash
python cli.py --api-key YOUR_KEY --api-secret YOUR_SECRET place-market \
  --symbol BTCUSDT --side BUY --quantity 0.001
```

---

## 📤 Sample Output

```
📋 Order Request Summary
   symbol=BTCUSDT | side=BUY | type=MARKET | quantity=0.001

✅ Order placed successfully!
────────────────────────────────────────
   orderId         4720391847
   symbol          BTCUSDT
   side            BUY
   type            MARKET
   status          FILLED
   origQty         0.001
   executedQty     0.001
   avgPrice        96432.50000
────────────────────────────────────────
```

---

## 📋 Logging

All activity is logged to `logs/trading_bot.log`:

- **DEBUG**: full request/response payloads (params, body)
- **INFO**: order summaries, successful placements
- **ERROR**: validation failures, API errors, network issues

Logs rotate automatically at 5 MB, keeping 3 backup files.

---

## ❌ Error Handling

| Error type | Behaviour |
|---|---|
| Invalid symbol / side / type | Validation error message, exit code 1 |
| Missing required flag (e.g. `--price`) | Clear CLI error, exit code 1 |
| Binance API error (e.g. -1121 invalid symbol) | Prints API error code + message |
| Network / timeout | Human-readable message, logged as ERROR |
| Unexpected exception | Full traceback in log file, clean message to stderr |

---

## 🧩 Architecture

| Layer | File | Responsibility |
|---|---|---|
| Transport | `bot/client.py` | HMAC signing, HTTP, raw API errors |
| Business logic | `bot/orders.py` | Order type builders, response formatting |
| Validation | `bot/validators.py` | Type checking, range checks, enum checks |
| CLI | `cli.py` | Argument parsing, subcommands, output rendering |
| Logging | `bot/logging_config.py` | Rotating file handler + console handler |

---

## 📦 Dependencies

```
requests>=2.31.0
```

Python 3.8+ required.

---

## 💡 Assumptions

- All orders are placed in **one-way position mode** (`positionSide=BOTH` default). If your account uses hedge mode, add `--position-side LONG/SHORT` (easy extension).
- Testnet base URL is hardcoded to `https://testnet.binancefuture.com` as required.
- Quantity precision must match the symbol's lot size rules on testnet (e.g., BTCUSDT minimum is 0.001).
- `STOP_MARKET` is the bonus third order type — it places a market order when `stopPrice` is hit.

---

## 🎁 Bonus Features

### 1. Stop-Market Order (3rd order type)
```bash
python cli.py place-stop --symbol BTCUSDT --side SELL --quantity 0.001 --stop-price 60000
```

### 2. Enhanced Interactive CLI
Full terminal UI with colored menus, guided prompts, inline validation:
```bash
python interactive.py
```
- Numbered main menu — no flags to remember
- Inline validation with instant error feedback  
- Spinner animations, color-coded BUY/SELL output
- Graceful Ctrl+C returns to main menu

### 3. Lightweight Web UI
```bash
pip install flask
python ui_server.py
# Open: http://localhost:5000
```
- Market / Limit / Stop-Market tabs
- BUY / SELL toggle with color coding
- Live order history panel
- Toast notifications for success/error
