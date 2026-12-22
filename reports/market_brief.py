#!/usr/bin/env python3
"""StockVersity independent after-market snapshot. Uses Yahoo Finance chart data; not an execution signal."""
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))
ASSETS = [
    ("NIFTY 50", "^NSEI", "pts"),
    ("SENSEX", "^BSESN", "pts"),
    ("INDIA VIX", "^INDIAVIX", ""),
    ("S&P 500", "^GSPC", "pts"),
    ("NASDAQ", "^IXIC", "pts"),
    ("NIKKEI 225", "^N225", "pts"),
    ("HANG SENG", "^HSI", "pts"),
    ("GOLD", "GC=F", "USD"),
    ("BRENT", "BZ=F", "USD"),
    ("BITCOIN", "BTC-USD", "USD"),
    ("USD/INR", "INR=X", "INR"),
    ("DOLLAR INDEX", "DX-Y.NYB", ""),
]

def fetch(symbol):
    encoded = urllib.parse.quote(symbol, safe="")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{encoded}?range=5d&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 StockVersity/1.0"})
    with urllib.request.urlopen(req, timeout=20) as response:
        payload = json.loads(response.read().decode("utf-8"))
    result = payload.get("chart", {}).get("result")
    if not result:
        raise ValueError("No quote returned")
    meta = result[0].get("meta", {})
    price = meta.get("regularMarketPrice")
    previous = meta.get("chartPreviousClose") or meta.get("previousClose")
    if price is None or previous in (None, 0):
        raise ValueError("Price or previous close unavailable")
    change = (price / previous - 1) * 100
    market_ts = meta.get("regularMarketTime")
    observed = datetime.fromtimestamp(market_ts, IST).strftime("%d %b %H:%M IST") if market_ts else "time unavailable"
    return float(price), change, observed, meta.get("currency", "")

def fmt_price(value):
    return f"{value:,.2f}" if abs(value) < 100000 else f"{value:,.0f}"

def main():
    now = datetime.now(IST)
    lines = [
        "📊 STOCKVERSITY | AFTER-MARKET SNAPSHOT",
        now.strftime("%A, %d %B %Y • Generated %H:%M IST"),
        "",
        "🇮🇳 INDIAN MARKET",
    ]
    indian = []
    global_rows = []
    for name, symbol, unit in ASSETS:
        try:
            price, change, observed, currency = fetch(symbol)
            sign = "+" if change >= 0 else ""
            suffix = f" {unit}" if unit else ""
            row = f"{'🟢' if change >= 0 else '🔴'} {name}: {fmt_price(price)}{suffix} ({sign}{change:.2f}%)"
            row += f"\n   <i>Quote time: {observed}</i>"
            (indian if name in ("NIFTY 50", "SENSEX", "INDIA VIX") else global_rows).append(row)
        except Exception as exc:
            row = f"⚪ {name}: unavailable ({type(exc).__name__})"
            (indian if name in ("NIFTY 50", "SENSEX", "INDIA VIX") else global_rows).append(row)
    lines.extend(indian)
    lines.extend(["", "🌍 GLOBAL & COMMODITIES"])
    lines.extend(global_rows)
    lines.extend([
        "",
        "🏦 FII/DII: Not included in this V1 snapshot; official cash-market figures are not yet connected. No figures have been estimated.",
        "",
        "Data source: Yahoo Finance chart feed. Quotes may be delayed; each available quote shows its source timestamp.",
        "For information only — not a trading recommendation. Verify prices with your broker before acting.",
        "",
        "StockVersity ❤️",
    ])
    message = "\n".join(lines)
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    body = json.dumps({
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=25) as response:
        result = json.loads(response.read().decode("utf-8"))
    if not result.get("ok"):
        raise RuntimeError("Telegram did not confirm delivery")
    print("StockVersity after-market snapshot delivered to Telegram.")

if __name__ == "__main__":
    main()
