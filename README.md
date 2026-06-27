# Stock Reporter Skill

A Hermes agent skill for automated US stock market daily reports: **prefetch market data → AI generate → dual-channel delivery**.

## Architecture

```
08:00  Hermes cron job
         ├─ prefetch.py          ← yfinance (~50 tickers)
         ├─ read prefetch_data.json + portfolio.json + daily_report.md
         ├─ Google News RSS for headlines
         ├─ generate report following daily_report.md structure
         ├─ write_file → reports/{DATE}.md
         └─ final response → auto-delivered to WeChat + Telegram
```

## Quick Start

### 1. Install dependencies

```bash
pip install yfinance lxml
```

### 2. Configure your portfolio

Edit `prefetch.py`:
- Add your ETF holdings to `TICKERS["portfolio_etfs"]`
- Add your stock holdings to `TICKERS["portfolio_stocks"]`
- Set `FOCUS_TICKERS` to tickers needing deep technicals (MA5, MA20, RSI-14, 52w range)

Edit `portfolio.json` (rename from `portfolio.example.json`):
- Fill in your actual holdings with shares and cost basis

### 3. Deploy as Hermes cron job

```
schedule: "0 8 * * 1-6"    # Mon-Sat at 8am Beijing time
deliver: weixin:<chat_id>,telegram:<chat_id>
```

The cron prompt should follow `daily_report.md` — it's self-contained and tells the agent what to do step by step.

## File Structure

| File | Purpose |
|------|---------|
| `prefetch.py` | yfinance data fetcher → `prefetch_data.json` |
| `daily_report.md` | Report prompt template (8-section) |
| `portfolio.json` | Structured holdings: ticker, shares, cost basis |
| `earnings_calendar.json` | Portfolio earnings calendar (optional) |
| `SKILL.md` | Skill definition for Hermes |
| `reports/{DATE}.md` | Generated daily reports |

## Report Structure (8 sections)

1. **一句话总结** — 3-5 sentence summary + market state tag
2. **大盘表现** — Index performance (SPY, QQQ, DIA, IWM, VIX, SOX)
3. **宏观环境** — Bonds, Fed, DXY/gold/oil/BTC, economic data
4. **板块与资金流** — 11 sectors ranked, fund flow direction
5. **重点个股** — Mag7, AI hardware, other movers
6. **🔍 持仓分析** — Your portfolio with technicals, news, and operation advice
7. **📅 财报日历** — Upcoming earnings with priority levels
8. **明日关注与风险** — Tomorrow's events, key levels, risks
9. **结论** — Summary, market phase, 3 signals to watch

## Key Design Decisions

- **yfinance prefetch**, not web scraping — 50+ tickers in ~8 seconds, no anti-scraping issues
- **Google News RSS** for headlines — reliable in Docker/cron environments where browser tools fail
- **Dual-channel delivery** — one report fans out to WeChat + Telegram
- **Report archiving** — every report saved locally as `reports/{DATE}.md`

## Focus Stock Technicals

The `do_focus()` helper in `prefetch.py` computes for each focus ticker:
- MA5, MA20, RSI-14
- 1-month and 52-week high/low
- Analyst consensus (target mean, recommendation, number of analysts)
- Volume (avg 1-month vs latest)

Data is stored in `prefetch_data.json` under `{TICKER}_FOCUS` keys.

## Earnings Calendar (Optional)

A companion `earnings_calendar.json` + weekly refresh cron can add earnings tracking:
- **Critical** (≤7 days): Red alert, suggest position reduction
- **Watch** (8-30 days): Listed in watch section
- **Info** (30+ days): One-line mention

## License

MIT
