# 📡 Macro Shock Radar

**An early-warning engine that turns oil, gas, gold and currency moves into prioritised, business-specific alerts, with the margin impact in percentage points and what to do about it.**

![tests](https://github.com/szfzainab/macro-shock-radar/actions/workflows/tests.yml/badge.svg)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![status](https://img.shields.io/badge/stage-MVP-orange)

![Dashboard](docs/dashboard.png)

---

## The problem

Small and mid-size importers, exporters and logistics firms are hit by macro shocks (a fuel spike, a currency slide, a gold rally) **weeks before they notice it in their accounts**. Large companies have treasury and risk teams; smaller ones have a spreadsheet and the news.

## What it does

1. **Learns the business** from a short profile: what it buys, what share of revenue each input costs, how much of a price rise it can pass on, where it sells and in which currency.
2. **Watches live signals** every month: WTI and Brent oil, natural gas, gold, US inflation and 22 currencies.
3. **Translates every move into the firm's own numbers:** *"this cuts about 6.0 percentage points from your 6% operating margin"*, not *"oil is up"*.
4. **Prioritises** with CRITICAL / HIGH / WATCH / INFO levels based on margin impact *and* how statistically unusual the move is. Each firm sets its own notification level and thresholds.
5. **Suggests actions:** hedge, lock in contracts, add surcharge clauses, change invoicing currency, or shift sales toward markets that benefit.

## It would have warned you in time (backtests)

Running the radar *as if it were* an earlier month, using only data available then:

| Business | As of | Top alert | Margin impact |
|---|---|---|---:|
| European freight forwarder | **Jun 2008** | 🔴 CRITICAL: diesel up 24% in 3 months | −3.1 pp |
| European freight forwarder | **Mar 2022** | 🔴 CRITICAL: diesel up 58% in 3 months | −7.3 pp |
| European freight forwarder | **Apr 2020** | 🟠 HIGH (favourable): diesel down 71% | +9.0 pp |
| European freight forwarder | **Oct 2026** (latest) | 🔴 CRITICAL: Brent up 48% in 3 months | −6.0 pp |

```bash
python -m radar --profile profiles/atlas_freight.yaml --as-of 2022-03
```

## Research-backed, not just rules

The opportunity detector uses an estimate from my own paper, **[Who Pays for Oil Shocks?](https://github.com/szfzainab/oil-shocks-growth)**: after an oil price spike, oil-exporting economies grow about **3.2% more over four years**. So when oil hits a 3-year high, a distributor selling into the Gulf gets a *demand upside* alert as well as a freight-cost warning.

## Quick start

```bash
git clone https://github.com/szfzainab/macro-shock-radar.git
cd macro-shock-radar
pip install -r requirements.txt

streamlit run app.py                                         # dashboard
python -m radar --profile profiles/kestrel_electronics.yaml  # Markdown brief in the terminal
python -m radar --profile profiles/lumen_jewelry.yaml --ai   # + AI executive summary (needs ANTHROPIC_API_KEY)
pytest                                                       # 9 tests
```

Works offline too (`--offline`, or the "Live data" toggle): a data snapshot is bundled.

## Write your own profile

```yaml
name: Atlas Freight GmbH
home_currency: EUR
operating_margin: 0.06
costs:
  - signal: oil_brent              # oil_wti | oil_brent | natgas | gold | us_cpi
    label: Diesel for the truck fleet
    share_of_revenue: 0.28
    pass_through: 0.55             # share of price rises recovered via surcharges
markets:
  - {name: Eurozone, currency: EUR, share_of_revenue: 0.70}
  - {name: United Kingdom, currency: GBP, share_of_revenue: 0.20}
  - {name: Switzerland, currency: CHF, share_of_revenue: 0.10}
notifications: {min_priority: WATCH, high_pp: 1.0, critical_pp: 2.0}
```

## How the scoring works

| Step | Formula |
|---|---|
| Cost shock | margin impact (pp) = −% price change × cost share × (1 − pass-through) |
| Currency shock | margin impact (pp) = −% change in (foreign per home) × (revenue share − cost share) in that currency |
| Unusualness | z-score of the 3-month log change vs the previous 10 years |
| CRITICAL | adverse, ≥ 2 pp, **and** either unusual (\|z\| ≥ 2) or wipes out more than half of operating profit |
| HIGH / WATCH | ≥ 1 pp / ≥ 0.3 pp or unusual. Favourable moves top out at HIGH. |

No look-ahead: every backtest only sees data up to its own month (tested).

## Architecture

```
radar/
├── data.py      # live feeds with snapshot fallback (oil, gas, gold, CPI, 22 FX rates)
├── signals.py   # changes, z-scores, 10-year percentiles, cross-currency rates
├── profile.py   # business profile + validation (YAML)
├── alerts.py    # cost, FX and opportunity detectors → prioritised Alert objects
├── brief.py     # Markdown brief, optional Claude-written executive summary
└── __main__.py  # CLI with --as-of backtesting
app.py           # Streamlit dashboard
profiles/        # 3 sample businesses: freight (DE), jewelry (US), electronics (SG)
```

## Roadmap

See **[docs/PRODUCT.md](docs/PRODUCT.md)** for the full product plan.

- [ ] News and policy feed (tariffs, sanctions, central-bank decisions) with LLM relevance scoring
- [ ] Email / WhatsApp / Slack delivery with quiet hours and per-user thresholds
- [ ] Second-round effects: competitor and customer exposure, sector demand
- [ ] Accounting integrations (Xero, QuickBooks) to auto-fill cost shares
- [ ] Hedging cost calculator

---

Built by **Syeda Zainab Fatima** (Economics, Data & CS, LUMS). MIT licence. *Not financial advice.*
