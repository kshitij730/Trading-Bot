#!/usr/bin/env python3
"""
ui_server.py — Lightweight Flask web UI for the trading bot.
Bonus: graphical dashboard to place orders and view responses.

Run:
  pip install flask
  python ui_server.py
  Open: http://localhost:5000
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from flask import Flask, jsonify, render_template_string, request

from bot import BinanceClientError, BinanceFuturesClient, OrderManager, setup_logger
from bot.validators import validate_order_type, validate_price, validate_quantity, validate_side, validate_stop_price, validate_symbol

logger = setup_logger("trading_bot.ui")
app = Flask(__name__)

# In-memory order history for the session
order_history: list[dict] = []


def get_manager():
    api_key    = os.getenv("BINANCE_API_KEY", "")
    api_secret = os.getenv("BINANCE_API_SECRET", "")
    if not api_key or not api_secret:
        raise ValueError("BINANCE_API_KEY and BINANCE_API_SECRET env vars must be set.")
    client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret)
    return client, OrderManager(client)


# ── HTML Template ──────────────────────────────────────────────────────────────
HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Binance Futures Bot</title>
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;600;700&family=Syne:wght@400;700;800&display=swap" rel="stylesheet">
<style>
  :root {
    --bg: #0a0c10;
    --surface: #111318;
    --surface2: #181c24;
    --border: #1e2330;
    --accent: #f0b90b;
    --accent2: #00d4aa;
    --red: #f6465d;
    --green: #0ecb81;
    --text: #eaecef;
    --muted: #5e6673;
    --font-mono: 'JetBrains Mono', monospace;
    --font-display: 'Syne', sans-serif;
  }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    background: var(--bg);
    color: var(--text);
    font-family: var(--font-mono);
    min-height: 100vh;
    display: grid;
    grid-template-rows: auto 1fr;
  }
  header {
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    padding: 0 2rem;
    height: 56px;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .logo {
    font-family: var(--font-display);
    font-weight: 800;
    font-size: 1.1rem;
    letter-spacing: -0.02em;
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }
  .logo-dot { width: 8px; height: 8px; background: var(--accent); border-radius: 50%; animation: pulse 2s infinite; }
  @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.3} }
  .status-pill {
    font-size: 0.7rem;
    background: rgba(14,203,129,0.1);
    color: var(--green);
    border: 1px solid rgba(14,203,129,0.2);
    padding: 3px 10px;
    border-radius: 20px;
    letter-spacing: 0.05em;
  }
  .layout {
    display: grid;
    grid-template-columns: 400px 1fr;
    height: calc(100vh - 56px);
    overflow: hidden;
  }
  .panel-left {
    border-right: 1px solid var(--border);
    overflow-y: auto;
    padding: 1.5rem;
    display: flex;
    flex-direction: column;
    gap: 1rem;
  }
  .panel-right {
    overflow-y: auto;
    padding: 1.5rem;
    display: flex;
    flex-direction: column;
    gap: 1rem;
  }
  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 1.25rem;
  }
  .card-title {
    font-family: var(--font-display);
    font-size: 0.8rem;
    font-weight: 700;
    letter-spacing: 0.1em;
    color: var(--muted);
    text-transform: uppercase;
    margin-bottom: 1rem;
  }
  .tab-group {
    display: flex;
    gap: 2px;
    background: var(--bg);
    border-radius: 6px;
    padding: 3px;
    margin-bottom: 1.25rem;
  }
  .tab {
    flex: 1;
    padding: 6px;
    border: none;
    background: transparent;
    color: var(--muted);
    font-family: var(--font-mono);
    font-size: 0.75rem;
    font-weight: 600;
    border-radius: 4px;
    cursor: pointer;
    transition: all 0.15s;
    letter-spacing: 0.05em;
  }
  .tab.active {
    background: var(--surface2);
    color: var(--accent);
  }
  .tab:hover:not(.active) { color: var(--text); }

  .side-toggle {
    display: flex;
    gap: 4px;
    margin-bottom: 1rem;
  }
  .side-btn {
    flex: 1;
    padding: 10px;
    border: 1px solid var(--border);
    background: transparent;
    font-family: var(--font-mono);
    font-size: 0.8rem;
    font-weight: 700;
    border-radius: 6px;
    cursor: pointer;
    transition: all 0.2s;
    letter-spacing: 0.08em;
  }
  .side-btn.buy { color: var(--green); border-color: rgba(14,203,129,0.2); }
  .side-btn.sell { color: var(--red); border-color: rgba(246,70,93,0.2); }
  .side-btn.buy.active { background: var(--green); color: #000; border-color: var(--green); }
  .side-btn.sell.active { background: var(--red); color: #fff; border-color: var(--red); }

  .field { margin-bottom: 1rem; }
  .field label {
    display: block;
    font-size: 0.7rem;
    color: var(--muted);
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: 6px;
  }
  .field input, .field select {
    width: 100%;
    background: var(--bg);
    border: 1px solid var(--border);
    color: var(--text);
    font-family: var(--font-mono);
    font-size: 0.85rem;
    padding: 10px 12px;
    border-radius: 6px;
    outline: none;
    transition: border-color 0.2s;
  }
  .field input:focus, .field select:focus { border-color: var(--accent); }
  .field .err {
    font-size: 0.7rem;
    color: var(--red);
    margin-top: 4px;
    display: none;
  }
  .field.invalid input { border-color: var(--red); }
  .field.invalid .err { display: block; }

  .submit-btn {
    width: 100%;
    padding: 13px;
    border: none;
    border-radius: 6px;
    font-family: var(--font-mono);
    font-size: 0.85rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    cursor: pointer;
    transition: all 0.2s;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
  }
  .submit-btn.buy-btn { background: var(--green); color: #000; }
  .submit-btn.sell-btn { background: var(--red); color: #fff; }
  .submit-btn:hover { filter: brightness(1.1); transform: translateY(-1px); }
  .submit-btn:active { transform: translateY(0); }
  .submit-btn:disabled { opacity: 0.5; cursor: not-allowed; transform: none; }

  /* History */
  .history-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 0.75rem;
  }
  .badge {
    background: var(--accent);
    color: #000;
    font-size: 0.65rem;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 10px;
  }
  .order-card {
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 1rem;
    margin-bottom: 0.75rem;
    animation: slideIn 0.3s ease;
    border-left: 3px solid var(--border);
  }
  .order-card.BUY { border-left-color: var(--green); }
  .order-card.SELL { border-left-color: var(--red); }
  @keyframes slideIn { from { opacity:0; transform: translateY(-8px); } to { opacity:1; transform:none; } }
  .order-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.5rem;
  }
  .order-symbol {
    font-family: var(--font-display);
    font-weight: 700;
    font-size: 0.95rem;
  }
  .order-id { font-size: 0.65rem; color: var(--muted); }
  .chip {
    font-size: 0.65rem;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 4px;
    letter-spacing: 0.05em;
  }
  .chip.MARKET { background: rgba(240,185,11,0.15); color: var(--accent); }
  .chip.LIMIT  { background: rgba(0,212,170,0.15);  color: var(--accent2); }
  .chip.STOP_MARKET { background: rgba(246,70,93,0.15); color: var(--red); }
  .chip.FILLED { background: rgba(14,203,129,0.15); color: var(--green); }
  .chip.NEW    { background: rgba(240,185,11,0.1);  color: var(--accent); }
  .order-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 4px 1rem;
    font-size: 0.72rem;
    color: var(--muted);
    margin-top: 0.5rem;
  }
  .order-grid span.val { color: var(--text); }
  .empty-state {
    text-align: center;
    padding: 3rem 1rem;
    color: var(--muted);
    font-size: 0.8rem;
  }
  .empty-state .icon { font-size: 2.5rem; margin-bottom: 0.75rem; }
  .toast {
    position: fixed;
    bottom: 1.5rem;
    right: 1.5rem;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 1rem 1.25rem;
    font-size: 0.8rem;
    max-width: 320px;
    transform: translateY(80px);
    opacity: 0;
    transition: all 0.3s cubic-bezier(0.34,1.56,0.64,1);
    z-index: 100;
    border-left: 3px solid var(--green);
  }
  .toast.error { border-left-color: var(--red); }
  .toast.show { transform: translateY(0); opacity: 1; }
  .spinner { display: none; width: 16px; height: 16px; border: 2px solid transparent; border-top-color: currentColor; border-radius: 50%; animation: spin 0.6s linear infinite; }
  @keyframes spin { to { transform: rotate(360deg); } }
  .loading .spinner { display: block; }
  .loading .btn-label { display: none; }
  ::-webkit-scrollbar { width: 4px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: var(--border); border-radius: 4px; }
</style>
</head>
<body>
<header>
  <div class="logo">
    <div class="logo-dot"></div>
    FUTURES BOT
  </div>
  <div class="status-pill">● TESTNET</div>
</header>

<div class="layout">
  <!-- LEFT: Order Form -->
  <div class="panel-left">
    <div class="card">
      <div class="card-title">New Order</div>

      <!-- Order type tabs -->
      <div class="tab-group">
        <button class="tab active" onclick="setType('MARKET')">MARKET</button>
        <button class="tab" onclick="setType('LIMIT')">LIMIT</button>
        <button class="tab" onclick="setType('STOP_MARKET')">STOP</button>
      </div>

      <!-- BUY / SELL -->
      <div class="side-toggle">
        <button class="side-btn buy active" onclick="setSide('BUY')">BUY</button>
        <button class="side-btn sell" onclick="setSide('SELL')">SELL</button>
      </div>

      <!-- Form fields -->
      <div class="field" id="f-symbol">
        <label>Symbol</label>
        <input id="symbol" type="text" value="BTCUSDT" placeholder="e.g. BTCUSDT" oninput="clearErr('f-symbol')">
        <div class="err">Invalid symbol. Use alphanumeric, e.g. BTCUSDT.</div>
      </div>

      <div class="field" id="f-quantity">
        <label>Quantity</label>
        <input id="quantity" type="number" value="" placeholder="e.g. 0.001" step="any" oninput="clearErr('f-quantity')">
        <div class="err">Quantity must be a positive number.</div>
      </div>

      <div class="field" id="f-price" style="display:none">
        <label>Limit Price (USDT)</label>
        <input id="price" type="number" placeholder="e.g. 98000" step="any" oninput="clearErr('f-price')">
        <div class="err">Price must be a positive number.</div>
      </div>

      <div class="field" id="f-stopPrice" style="display:none">
        <label>Stop Price (USDT)</label>
        <input id="stopPrice" type="number" placeholder="e.g. 60000" step="any" oninput="clearErr('f-stopPrice')">
        <div class="err">Stop price must be a positive number.</div>
      </div>

      <div class="field" id="f-tif" style="display:none">
        <label>Time-In-Force</label>
        <select id="tif">
          <option value="GTC">GTC — Good Till Cancelled</option>
          <option value="IOC">IOC — Immediate or Cancel</option>
          <option value="FOK">FOK — Fill or Kill</option>
        </select>
      </div>

      <button class="submit-btn buy-btn" id="submit-btn" onclick="placeOrder()">
        <div class="spinner"></div>
        <span class="btn-label">PLACE BUY ORDER</span>
      </button>
    </div>
  </div>

  <!-- RIGHT: Order History -->
  <div class="panel-right">
    <div class="history-header">
      <span style="font-family:var(--font-display);font-weight:700;font-size:1rem">Order History</span>
      <span class="badge" id="count">0</span>
    </div>
    <div id="history-list">
      <div class="empty-state">
        <div class="icon">📋</div>
        No orders yet. Place your first order.
      </div>
    </div>
  </div>
</div>

<div class="toast" id="toast"></div>

<script>
let currentType = 'MARKET';
let currentSide = 'BUY';
let orders = [];

function setType(t) {
  currentType = t;
  document.querySelectorAll('.tab').forEach((el, i) => {
    el.classList.toggle('active', ['MARKET','LIMIT','STOP_MARKET'][i] === t);
  });
  document.getElementById('f-price').style.display    = t === 'LIMIT' ? '' : 'none';
  document.getElementById('f-tif').style.display      = t === 'LIMIT' ? '' : 'none';
  document.getElementById('f-stopPrice').style.display = t === 'STOP_MARKET' ? '' : 'none';
}

function setSide(s) {
  currentSide = s;
  document.querySelector('.side-btn.buy').classList.toggle('active', s === 'BUY');
  document.querySelector('.side-btn.sell').classList.toggle('active', s === 'SELL');
  const btn = document.getElementById('submit-btn');
  btn.className = 'submit-btn ' + (s === 'BUY' ? 'buy-btn' : 'sell-btn');
  document.querySelector('.btn-label').textContent = `PLACE ${s} ORDER`;
}

function clearErr(id) { document.getElementById(id).classList.remove('invalid'); }

function showField(id, valid) {
  const el = document.getElementById(id);
  if (!valid) el.classList.add('invalid');
  return valid;
}

function validateForm() {
  let ok = true;
  const sym = document.getElementById('symbol').value.trim();
  if (!sym || !/^[a-zA-Z0-9]+$/.test(sym)) ok = showField('f-symbol', false) && ok;
  const qty = parseFloat(document.getElementById('quantity').value);
  if (!qty || qty <= 0) ok = showField('f-quantity', false) && ok;
  if (currentType === 'LIMIT') {
    const pr = parseFloat(document.getElementById('price').value);
    if (!pr || pr <= 0) ok = showField('f-price', false) && ok;
  }
  if (currentType === 'STOP_MARKET') {
    const sp = parseFloat(document.getElementById('stopPrice').value);
    if (!sp || sp <= 0) ok = showField('f-stopPrice', false) && ok;
  }
  return ok;
}

async function placeOrder() {
  if (!validateForm()) return;
  const btn = document.getElementById('submit-btn');
  btn.disabled = true;
  btn.classList.add('loading');

  const body = {
    symbol:     document.getElementById('symbol').value.trim().toUpperCase(),
    side:       currentSide,
    order_type: currentType,
    quantity:   parseFloat(document.getElementById('quantity').value),
    price:      currentType === 'LIMIT' ? parseFloat(document.getElementById('price').value) : null,
    stop_price: currentType === 'STOP_MARKET' ? parseFloat(document.getElementById('stopPrice').value) : null,
    time_in_force: currentType === 'LIMIT' ? document.getElementById('tif').value : null,
  };

  try {
    const res = await fetch('/api/order', {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify(body)
    });
    const data = await res.json();
    if (data.success) {
      addOrder(data.order);
      showToast('Order placed: ' + data.order.orderId, false);
    } else {
      showToast('Error: ' + data.error, true);
    }
  } catch(e) {
    showToast('Network error: ' + e.message, true);
  } finally {
    btn.disabled = false;
    btn.classList.remove('loading');
  }
}

function addOrder(o) {
  orders.unshift(o);
  document.getElementById('count').textContent = orders.length;
  renderHistory();
}

function renderHistory() {
  const list = document.getElementById('history-list');
  if (!orders.length) {
    list.innerHTML = '<div class="empty-state"><div class="icon">📋</div>No orders yet.</div>';
    return;
  }
  list.innerHTML = orders.map(o => `
    <div class="order-card ${o.side}">
      <div class="order-top">
        <div>
          <div class="order-symbol">${o.symbol}</div>
          <div class="order-id">${o.time || ''}</div>
        </div>
        <div style="display:flex;gap:6px;align-items:center">
          <span class="chip ${o.type}">${o.type}</span>
          <span class="chip ${o.status}">${o.status}</span>
        </div>
      </div>
      <div class="order-grid">
        <span>Side</span><span class="val" style="color:${o.side==='BUY'?'var(--green)':'var(--red)'}">${o.side}</span>
        <span>Order ID</span><span class="val">${o.orderId}</span>
        <span>Quantity</span><span class="val">${o.origQty}</span>
        <span>Executed</span><span class="val">${o.executedQty}</span>
        ${o.avgPrice && o.avgPrice !== '0' ? `<span>Avg Price</span><span class="val">${parseFloat(o.avgPrice).toFixed(2)}</span>` : ''}
        ${o.price && o.price !== '0' ? `<span>Limit Price</span><span class="val">${parseFloat(o.price).toFixed(2)}</span>` : ''}
        ${o.stopPrice && o.stopPrice !== '0' ? `<span>Stop Price</span><span class="val">${parseFloat(o.stopPrice).toFixed(2)}</span>` : ''}
      </div>
    </div>
  `).join('');
}

function showToast(msg, isError) {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.className = 'toast' + (isError ? ' error' : '') + ' show';
  setTimeout(() => t.classList.remove('show'), 4000);
}

setSide('BUY');
setType('MARKET');
</script>
</body>
</html>"""


@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/api/order", methods=["POST"])
def place_order():
    data = request.get_json()
    try:
        client, manager = get_manager()

        symbol     = validate_symbol(data.get("symbol", ""))
        side       = validate_side(data.get("side", ""))
        order_type = validate_order_type(data.get("order_type", ""))
        quantity   = validate_quantity(data.get("quantity", 0))

        if order_type == "MARKET":
            resp = manager.place_market_order(symbol=symbol, side=side, quantity=quantity)
        elif order_type == "LIMIT":
            price = validate_price(data.get("price"), "LIMIT")
            tif   = data.get("time_in_force", "GTC")
            resp = manager.place_limit_order(symbol=symbol, side=side, quantity=quantity, price=price, time_in_force=tif)
        elif order_type == "STOP_MARKET":
            stop_price = validate_stop_price(data.get("stop_price"), "STOP_MARKET")
            resp = manager.place_stop_market_order(symbol=symbol, side=side, quantity=quantity, stop_price=stop_price)
        else:
            return jsonify({"success": False, "error": f"Unsupported order type: {order_type}"}), 400

        resp["time"] = datetime.now().strftime("%H:%M:%S")
        return jsonify({"success": True, "order": resp})

    except ValueError as e:
        logger.error("Validation error: %s", e)
        return jsonify({"success": False, "error": str(e)}), 400
    except BinanceClientError as e:
        logger.error("Binance error %s: %s", e.code, e.msg)
        return jsonify({"success": False, "error": f"Binance [{e.code}]: {e.msg}"}), 400
    except Exception as e:
        logger.exception("Unexpected error: %s", e)
        return jsonify({"success": False, "error": str(e)}), 500


if __name__ == "__main__":
    print("\n  🤖 Binance Futures Bot — Web UI")
    print("  ─────────────────────────────────")
    print("  URL: http://localhost:5000")
    print("  Set BINANCE_API_KEY and BINANCE_API_SECRET before starting.\n")
    app.run(debug=False, port=5000)
