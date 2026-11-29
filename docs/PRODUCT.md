# Product Plan: Macro Shock Radar

> One-line: **A risk analyst for every small and mid-size trading business. It watches the world economy and tells you, in your own numbers, what to do before a shock hits your margins.**

## 1. Customer and problem

| | |
|---|---|
| **Beachhead customer** | Importers, exporters and freight / logistics firms with US$5–200M revenue in Europe, North America and Asia-Pacific |
| **Buyer** | Owner, CFO or finance manager (no in-house treasury team) |
| **Pain** | Commodity and currency swings move margins by several points, but signals arrive as generic news. Firms react a quarter late. |
| **Today's alternatives** | Bank FX desks (sell products, not advice), Bloomberg terminals (≈US$30k/yr, built for traders), consultants (slow, expensive), spreadsheets |

## 2. Why now

- 2020–2026 brought the largest commodity and currency swings in decades (COVID collapse, the 2022 energy shock, and the 2026 oil spike: Brent +48% in three months).
- LLMs make it cheap to turn raw signals into plain-language, firm-specific explanations.
- Public data feeds are free and reliable, so the core product costs almost nothing to run.

## 3. Product

**MVP (this repo):** profile → signals → margin-impact scoring → prioritised alerts → actions; dashboard; backtests.

**Next 3 releases:**
1. *Delivery:* email / WhatsApp / Slack alerts with each user's own severity, timing and quiet-hours settings.
2. *News and policy layer:* tariff, sanction and central-bank news, scored for relevance to the profile by an LLM, with sources linked.
3. *Second-round effects:* customers' and suppliers' exposures, sector demand, shipping-lane disruptions.

## 4. Business model

| Plan | Price (per month) | For |
|---|---:|---|
| Starter | $49 | 1 profile, monthly scan, email alerts |
| Growth | $199 | 5 profiles, weekly scan, news layer, Slack/WhatsApp |
| Pro | $499+ | API access, accounting integrations, hedging calculator |

Premium news sources (e.g. paid wires) are **bring-your-own-licence** connectors, so the customer pays the publisher directly.

**Go-to-market:** 10 discounted design partners in exchange for data and feedback → case studies → partnerships with freight associations, trade-finance banks and accounting firms who resell to their clients.

## 5. Moat over time

1. **Profiles and outcomes data:** which alerts users acted on and what happened next, used to calibrate scoring.
2. **Research-backed models:** e.g. the oil-shock demand elasticities in the companion paper.
3. **Workflow integration:** once connected to accounting software and alert channels, switching costs rise.

## 6. Key metrics

Alert precision (share rated "useful"), time from shock to alert, weekly active profiles, design-partner conversion, net revenue retention.

## 7. Risks and how they're handled

| Risk | Mitigation |
|---|---|
| Alerts feel generic | Every alert is in the firm's own pp-of-margin terms; users tune thresholds |
| Wrong advice → liability | Actions are framed as options, never trade instructions; clear disclaimer |
| Data feed outage | Bundled snapshot fallback; multiple sources per signal on the roadmap |
| Large incumbents copy it | Focus on the underserved SME segment and deep workflow integration |
