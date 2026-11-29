"""A business profile: what the company buys, where it sells, and how it wants to be alerted."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

PRIORITIES = ["INFO", "WATCH", "HIGH", "CRITICAL"]


@dataclass
class CostExposure:
    signal: str                 # e.g. "oil_brent", "gold", "natgas"
    label: str                  # e.g. "Diesel for trucks"
    share_of_revenue: float     # this input's cost as a share of revenue (0-1)
    pass_through: float = 0.0   # share of a price rise you can pass on to customers (0-1)


@dataclass
class Market:
    name: str
    currency: str               # ISO code the revenue is invoiced in
    share_of_revenue: float
    oil_exporter: bool = False  # demand tends to RISE after oil shocks (see oil-shocks-growth)


@dataclass
class Notifications:
    min_priority: str = "WATCH"
    high_pp: float = 1.0        # margin hit (percentage points) that makes an alert HIGH
    critical_pp: float = 2.0    # ... and CRITICAL (when the move is also unusual)
    watch_pp: float = 0.3


@dataclass
class BusinessProfile:
    name: str
    description: str
    home_currency: str
    operating_margin: float
    costs: list[CostExposure] = field(default_factory=list)
    markets: list[Market] = field(default_factory=list)
    currency_costs: dict[str, float] = field(default_factory=dict)  # ccy -> cost share of revenue
    notifications: Notifications = field(default_factory=Notifications)

    def validate(self) -> None:
        total = sum(m.share_of_revenue for m in self.markets)
        if self.markets and abs(total - 1) > 0.01:
            raise ValueError(f"market revenue shares must sum to 1 (got {total:.2f})")
        if self.notifications.min_priority not in PRIORITIES:
            raise ValueError(f"min_priority must be one of {PRIORITIES}")
        for c in self.costs:
            if not 0 <= c.pass_through <= 1:
                raise ValueError(f"pass_through for {c.label} must be in [0, 1]")

    @classmethod
    def from_yaml(cls, path: str | Path) -> "BusinessProfile":
        d = yaml.safe_load(Path(path).read_text())
        p = cls(
            name=d["name"], description=d.get("description", ""),
            home_currency=d.get("home_currency", "USD"),
            operating_margin=float(d.get("operating_margin", 0.1)),
            costs=[CostExposure(**c) for c in d.get("costs", [])],
            markets=[Market(**m) for m in d.get("markets", [])],
            currency_costs={k: float(v) for k, v in d.get("currency_costs", {}).items()},
            notifications=Notifications(**d.get("notifications", {})),
        )
        p.validate()
        return p
