#!/usr/bin/env python3
"""Prefetch market data via yfinance. Saves JSON for daily report generation.

Desensitized version — no personal holdings. Configure TICKETS and FOCUS_TICKERS
to match your own portfolio.
"""

import json, sys, os
from datetime import datetime, timedelta

import yfinance as yf

# Yesterday Beijing time
today_cn = datetime.now()
yesterday = today_cn - timedelta(days=1)
report_date = yesterday.strftime("%Y-%m-%d")

OUTPUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prefetch_data.json")

# ── Tickers ──────────────────────────────────────────────
# Customize these groups for your own report. Add your portfolio tickers
# under "portfolio_etfs" and "portfolio_stocks".
TICKERS = {
    "indices": {
        "SPY": "^GSPC", "QQQ": "^NDX", "DIA": "^DJI",
        "IWM": "^RUT", "SMH": "SMH", "SOX": "^SOX",
        "IXIC": "^IXIC",
    },
    "vix": {"VIX": "^VIX"},
    "sectors": {
        "XLK": "XLK", "XLC": "XLC", "XLY": "XLY", "XLF": "XLF",
        "XLI": "XLI", "XLV": "XLV", "XLP": "XLP", "XLE": "XLE",
        "XLU": "XLU", "XLB": "XLB", "XLRE": "XLRE",
    },
    "mag7": {
        "NVDA": "NVDA", "MSFT": "MSFT", "AAPL": "AAPL",
        "GOOGL": "GOOGL", "AMZN": "AMZN", "META": "META", "TSLA": "TSLA",
    },
    "ai_hardware": {
        "AVGO": "AVGO", "AMD": "AMD", "MRVL": "MRVL", "SMCI": "SMCI",
        "DELL": "DELL", "ARM": "ARM", "MU": "MU", "INTC": "INTC",
    },
    "commodities": {
        "GLD": "GLD", "USO": "USO", "DXY": "DX-Y.NYB",
    },
    "crypto": {
        "BTC": "BTC-USD", "ETH": "ETH-USD",
    },
    "bonds": {
        "TLT": "TLT", "SHY": "SHY",
    },
    # ── Add your portfolio tickers here ──────────────────
    "portfolio_etfs": {
        # Example: "ARKK": "ARKK", "SOXX": "SOXX",
    },
    "portfolio_stocks": {
        # Example: "AAPL": "AAPL", "MSFT": "MSFT",
    },
}

ALL_TICKERS = []
for group in TICKERS.values():
    ALL_TICKERS.extend(group.values())
# Deduplicate (QQQ/SMH appear in both indices and portfolio_etfs)
ALL_TICKERS = list(dict.fromkeys(ALL_TICKERS))

# ── Helper: Focus Stock Technicals ──────────────────────
def do_focus(ticker: str, data: dict):
    """Fetch extended technicals for a focus stock → {TICKER}_FOCUS."""
    try:
        t = yf.Ticker(ticker)
        hist_1m = t.history(period="1mo")
        hist_3m = t.history(period="3mo")
        if hist_1m.empty:
            data[f"{ticker}_FOCUS"] = {"error": "no 1mo data"}
            return
        closes_1m = hist_1m["Close"]
        closes_3m = hist_3m["Close"] if not hist_3m.empty else closes_1m
        ma5 = float(closes_1m.tail(5).mean())
        ma20 = float(closes_3m.tail(20).mean()) if len(closes_3m) >= 20 else None
        delta = closes_3m.diff()
        gain = delta.where(delta > 0, 0.0).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0.0)).rolling(14).mean()
        rs = gain / loss.replace(0, float('nan'))
        rsi = float(100 - (100 / (1 + rs.iloc[-1]))) if not rs.empty else None
        high_1m = float(closes_1m.max())
        low_1m = float(closes_1m.min())
        info = t.info
        data[f"{ticker}_FOCUS"] = {
            "close": float(closes_1m.iloc[-1]),
            "ma5": round(ma5, 2),
            "ma20": round(ma20, 2) if ma20 else None,
            "rsi14": round(rsi, 1) if rsi else None,
            "high_1m": round(high_1m, 2),
            "low_1m": round(low_1m, 2),
            "high_52w": info.get("fiftyTwoWeekHigh"),
            "low_52w": info.get("fiftyTwoWeekLow"),
            "target_mean": info.get("targetMeanPrice"),
            "recommendation": info.get("recommendationKey"),
            "num_analysts": info.get("numberOfAnalystOpinions"),
            "volume_avg_1m": int(hist_1m["Volume"].mean()),
            "volume_latest": int(hist_1m["Volume"].iloc[-1]),
            "closes_1m": [round(float(c), 2) for c in closes_1m.tail(10)],
        }
        print(f"  {ticker}_FOCUS: ${data[f'{ticker}_FOCUS']['close']:.2f} | MA5=${ma5:.2f} MA20=${ma20:.2f} RSI={rsi}")
    except Exception as e:
        data[f"{ticker}_FOCUS"] = {"error": str(e)[:120]}
        print(f"  {ticker}_FOCUS error: {e}")


# ── Fetch ─────────────────────────────────────────────────
print(f"Fetching {len(ALL_TICKERS)} tickers for {report_date}...")

data: dict = {"report_date": report_date, "fetched_at": datetime.now().isoformat()}

# ── Configure your focus tickers here ────────────────────
# These get extended technicals (MA5, MA20, RSI-14, 52w range, analyst consensus)
FOCUS_TICKERS = [
    # "MSFT", "NVDA", "AAPL",  # add your own
]

try:
    tickers = yf.Tickers(" ".join(ALL_TICKERS))
    for name, symbol in [(n, s) for g in TICKERS.values() for n, s in g.items()]:
        try:
            t = tickers.tickers.get(symbol)
            if t is None:
                data[name] = {"error": "not found"}
                continue
            hist = t.history(period="5d")
            if hist.empty:
                data[name] = {"error": "no data"}
                continue
            latest = hist.iloc[-1]
            prev = hist.iloc[-2] if len(hist) > 1 else None
            close = float(latest["Close"])
            prev_close = float(prev["Close"]) if prev is not None else None
            change_pct = round((close - prev_close) / prev_close * 100, 2) if prev_close else None
            data[name] = {
                "close": close,
                "change_pct": change_pct,
                "volume": int(latest.get("Volume", 0)),
                "high": float(latest["High"]),
                "low": float(latest["Low"]),
                "open": float(latest["Open"]),
            }
            print(f"  {name}: {close} ({change_pct:+.2f}%)" if change_pct else f"  {name}: {close}")
        except Exception as e:
            data[name] = {"error": str(e)[:100]}
except Exception as e:
    print(f"FATAL: {e}")
    data["fatal_error"] = str(e)

# ── Focus Stock Technicals ──────────────────────────────
for ft in FOCUS_TICKERS:
    do_focus(ft, data)

# ── Write ─────────────────────────────────────────────────
os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
with open(OUTPUT, "w") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)

# Count ticket successes (exclude report_date, fetched_at, and *_FOCUS keys)
meta_keys = sum(1 for k in data if k.endswith("_FOCUS") or k in ("report_date", "fetched_at"))
ticket_count = len(data) - meta_keys
success_count = sum(1 for k, v in data.items() if isinstance(v, dict) and "close" in v and not k.endswith("_FOCUS"))
print(f"\nSaved to {OUTPUT}")
print(f"Got {success_count}/{ticket_count} tickers successfully")
