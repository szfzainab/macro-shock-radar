"""Macro Shock Radar: an early-warning engine that turns macro signals into business-specific alerts."""
from .data import load_signals
from .profile import BusinessProfile
from .alerts import scan, margin_at_risk
from .brief import render_markdown

__all__ = ["load_signals", "BusinessProfile", "scan", "margin_at_risk", "render_markdown"]
__version__ = "0.1.0"
