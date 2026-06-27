---
name: stock-reporter-skill
description: Automated US stock market daily report — yfinance prefetch → AI generation → multi-channel delivery.
version: 1.0.0
---

# Stock Reporter Skill

Generate a concise US stock market daily report via Hermes cron: pre-fetch market data with yfinance, generate the report, save locally, and deliver to WeChat + Telegram.

## Architecture

```
08:00  Hermes cron job
         ├─ prefetch.py          ← yfinance (~50 tickers)
         ├─ read prefetch_data.json + portfolio.json + daily_report.md
         ├─ Google News RSS for headlines
         ├─ generate report following daily_report.md structure
         ├─ write_file → reports/{DATE}.md
         └─ final response → auto-delivered
```

## Files

| File | Purpose |
|------|---------|
| `prefetch.py` | yfinance data fetcher → `prefetch_data.json` |
| `daily_report.md` | Report prompt template (8-section) |
| `portfolio.json` | Structured holdings: ticker, shares, cost basis |

## Prompt Structure (8 sections)

1. 一句话总结 (3-5 sentences + market state tag)
2. 大盘表现 (indices in list format)
3. 宏观环境 (bonds, Fed, DXY/gold/oil/BTC, econ data)
4. 板块与资金流 (11 sectors ranked, fund flow direction)
5. 重点个股 (Mag7, AI hardware, other movers)
6. 🔍 持仓分析 (user's positions — deep technicals, position tracking, operation advice)
7. 📅 财报日历 (upcoming earnings with priority levels)
8. 明日关注与风险 (tomorrow's data/events, key levels, risks)
9. 结论 (summary, market phase, 3 signals to watch)

Target: <8000 chars, list format, no tables, no HTML.

## Cron Setup

```
schedule: "0 8 * * 1-6"     # Mon-Sat at 8am Beijing
deliver: weixin:<chat_id>,telegram:<chat_id>
```

The cron prompt should be self-contained and follow `daily_report.md` step by step.

## Key Decisions

- **yfinance prefetch**, not web scraping — 50+ tickers in ~8s, no anti-scraping
- **Google News RSS** for headlines — reliable in Docker/cron where browser tools fail
- **Dual-channel delivery** — one response fans out to all targets
- **Report archiving** — every report saved as `reports/{DATE}.md`

## Pitfalls

- **yfinance needs proxy in Docker**: set `http_proxy`/`https_proxy` in cron commands
- **Docker venv python**: Use `/opt/hermes/.venv/bin/python` — yfinance must be installed there
- **News in cron**: use direct `terminal()` calls with `curl` + `grep`, not browser tools or subagents
- **Dual delivery syntax**: comma-separated targets: `weixin:<id>,telegram:<id>`
