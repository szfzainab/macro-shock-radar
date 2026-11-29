"""Translate signal moves into prioritised, business-specific alerts with suggested actions."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .data import describe
from .profile import BusinessProfile, PRIORITIES
from .signals import SignalState, state, cross_rate

# From the companion research repo (szfzainab/oil-shocks-growth): a 1-s.d. (11.2 log-point)
# net oil price increase raises net exporters' real GDP by ~3.2% after four years.
EXPORTER_GDP_PER_LOGPT = 3.2 / 11.2


@dataclass
class Alert:
    priority: str
    kind: str                    # "cost", "fx", "opportunity"
    title: str
    what_happened: str
    why_it_matters: str
    actions: list[str]
    margin_impact_pp: float      # + helps margin, - hurts (percentage points of revenue)
    signal: str
    z_score: float
    evidence: dict = field(default_factory=dict)

    @property
    def rank(self) -> int:
        return PRIORITIES.index(self.priority)


def _priority(impact_pp: float, z: float, n, margin: float = 1.0) -> str:
    """CRITICAL = big hit that is either statistically unusual or wipes out half your profit."""
    a = abs(impact_pp)
    severe = impact_pp < 0 and a >= 50 * margin
    if impact_pp < 0 and a >= n.critical_pp and (abs(z) >= 2 or severe):
        return "CRITICAL"
    if a >= n.high_pp:          # favourable moves top out at HIGH: an opportunity, not a threat
        return "HIGH"
    if a >= n.watch_pp or abs(z) >= 2:
        return "WATCH"
    return "INFO"


def _fmt(x: float) -> str:
    return f"{x:+.1f}%"


COST_ACTIONS_UP = [
    "Lock in prices now: forward-buy or sign a fixed-price supply contract for the next 3-6 months.",
    "Add or raise a surcharge clause ({label}) in new customer contracts.",
    "Review which products have the thinnest margins and reprice those first.",
]
COST_ACTIONS_DOWN = [
    "Avoid locking in long fixed-price purchase contracts while prices are falling.",
    "Use the margin room to win share: consider targeted price cuts or promotions.",
]
FX_ACTIONS_WEAK = [
    "Hedge expected {ccy} receipts for the next 3-6 months with forwards.",
    "Ask new {ccy} customers to be invoiced in {home} (or a stronger currency).",
    "Build an FX adjustment clause into contracts longer than 3 months.",
]
FX_ACTIONS_STRONG = [
    "Consider converting {ccy} cash balances to {home} while the rate is favourable.",
    "Offer {ccy}-priced discounts to win volume while your margin is cushioned.",
]


def cost_alerts(p: BusinessProfile, signals, as_of=None) -> list[Alert]:
    out = []
    for c in p.costs:
        s: SignalState = state(signals[c.signal], c.signal, as_of)
        name, unit = describe(c.signal)
        impact = -s.chg_3m * c.share_of_revenue * (1 - c.pass_through)
        pr = _priority(impact, s.z_3m, p.notifications, p.operating_margin)
        up = s.chg_3m > 0
        acts = [a.format(label=c.label) for a in (COST_ACTIONS_UP if up else COST_ACTIONS_DOWN)]
        out.append(Alert(
            priority=pr, kind="cost",
            title=f"{name} {'up' if up else 'down'} {abs(s.chg_3m):.0f}% in 3 months: {c.label}",
            what_happened=(f"{name} is at {s.level:,.2f} {unit} ({s.as_of:%b %Y}). 3-month change "
                           f"{_fmt(s.chg_3m)}, 12-month {_fmt(s.chg_12m)}. This move is "
                           f"{abs(s.z_3m):.1f} standard deviations from normal; the price is above "
                           f"{s.pct_10y:.0f}% of the last 10 years."),
            why_it_matters=(f"{c.label} costs about {c.share_of_revenue:.0%} of revenue and you pass on "
                            f"~{c.pass_through:.0%} of price changes, so this move "
                            f"{'cuts' if impact < 0 else 'adds'} roughly {abs(impact):.1f} percentage "
                            f"points {'from' if impact < 0 else 'to'} your operating margin "
                            f"(currently {p.operating_margin:.0%})."),
            actions=acts, margin_impact_pp=impact, signal=c.signal, z_score=s.z_3m,
            evidence={"level": s.level, "chg_3m": s.chg_3m, "chg_12m": s.chg_12m, "z": s.z_3m},
        ))
    return out


def fx_alerts(p: BusinessProfile, signals, as_of=None) -> list[Alert]:
    home = p.home_currency
    rev = {}
    for m in p.markets:
        rev[m.currency] = rev.get(m.currency, 0) + m.share_of_revenue
    out = []
    for ccy in sorted(set(rev) | set(p.currency_costs)):
        if ccy == home:
            continue
        net = rev.get(ccy, 0) - p.currency_costs.get(ccy, 0)
        if abs(net) < 1e-9:
            continue
        x = cross_rate(signals, ccy, home)
        s = state(x, f"fx_{ccy}{home}", as_of)
        impact = -s.chg_3m * net               # ccy per home up => ccy weaker => lower home value
        pr = _priority(impact, s.z_3m, p.notifications, p.operating_margin)
        weak = s.chg_3m > 0
        long_ccy = net > 0
        tmpl = FX_ACTIONS_WEAK if (weak == long_ccy) else FX_ACTIONS_STRONG
        out.append(Alert(
            priority=pr, kind="fx",
            title=f"{ccy} {'weakened' if weak else 'strengthened'} {abs(s.chg_3m):.1f}% vs {home} in 3 months",
            what_happened=(f"{ccy}/{home} at {s.level:,.4f} ({s.as_of:%b %Y}); 3-month "
                           f"{_fmt(s.chg_3m)}, 12-month {_fmt(s.chg_12m)}; z-score {s.z_3m:+.1f}."),
            why_it_matters=(f"You are net {'long' if long_ccy else 'short'} {ccy} by "
                            f"{abs(net):.0%} of revenue, so this move "
                            f"{'cuts' if impact < 0 else 'adds'} about {abs(impact):.2f} pp "
                            f"{'from' if impact < 0 else 'to'} your margin when converted to {home}."),
            actions=[a.format(ccy=ccy, home=home) for a in tmpl],
            margin_impact_pp=impact, signal=f"fx_{ccy}", z_score=s.z_3m,
            evidence={"rate": s.level, "chg_3m": s.chg_3m, "net_exposure": net},
        ))
    return out


def opportunity_alerts(p: BusinessProfile, signals, as_of=None) -> list[Alert]:
    share = sum(m.share_of_revenue for m in p.markets if m.oil_exporter)
    if share == 0:
        return []
    oil = signals["oil_brent"].dropna()
    if as_of is not None:
        oil = oil[oil.index <= as_of]
    lp = 100 * np.log(oil)
    nopi = max(0.0, float(lp.iloc[-1] - lp.iloc[-37:-1].max()))   # Hamilton: beat 3-yr high?
    if nopi <= 0:
        return []
    gdp = nopi * EXPORTER_GDP_PER_LOGPT
    upside = share * gdp
    names = ", ".join(m.name for m in p.markets if m.oil_exporter)
    pr = "HIGH" if upside >= p.notifications.high_pp else "WATCH"
    return [Alert(
        priority=pr, kind="opportunity",
        title=f"Oil at a 3-year high: demand upside in {names}",
        what_happened=(f"Brent is {nopi:.0f} log points above its highest level of the previous "
                       f"3 years ({oil.index[-1]:%b %Y}): a 'net oil price increase' (Hamilton)."),
        why_it_matters=(f"Historically, oil exporters' GDP rises ~{gdp:.1f}% over 4 years after a shock "
                        f"this size (oil-shocks-growth research). With {share:.0%} of revenue there, "
                        f"that implies roughly +{upside:.1f}% revenue upside if demand tracks GDP."),
        actions=[f"Shift sales and marketing budget toward {names} for the next 2-4 quarters.",
                 "Check stock levels and lead times so you can serve higher demand there.",
                 "Note: estimate is an average with wide uncertainty; treat as directional."],
        margin_impact_pp=0.0, signal="oil_brent", z_score=0.0,
        evidence={"nopi_logpts": nopi, "implied_gdp_pct": gdp, "share": share},
    )]


def scan(p: BusinessProfile, signals: dict[str, pd.Series], as_of=None) -> list[Alert]:
    """Run every detector and return alerts at/above the profile's minimum priority, worst first."""
    as_of = pd.Timestamp(as_of) if as_of is not None else None
    alerts = cost_alerts(p, signals, as_of) + fx_alerts(p, signals, as_of) \
        + opportunity_alerts(p, signals, as_of)
    floor = PRIORITIES.index(p.notifications.min_priority)
    alerts = [a for a in alerts if a.rank >= floor]
    return sorted(alerts, key=lambda a: (-a.rank, -abs(a.margin_impact_pp)))


def margin_at_risk(alerts: list[Alert]) -> float:
    return float(sum(a.margin_impact_pp for a in alerts))
