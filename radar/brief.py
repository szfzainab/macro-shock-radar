"""Render alerts as a Markdown executive brief. Optionally polished by Claude if an API key is set."""
from __future__ import annotations

import os

from .alerts import Alert, margin_at_risk
from .profile import BusinessProfile

ICON = {"CRITICAL": "🔴", "HIGH": "🟠", "WATCH": "🟡", "INFO": "⚪"}


def render_markdown(p: BusinessProfile, alerts: list[Alert], as_of: str, source: str) -> str:
    net = margin_at_risk(alerts)
    lines = [f"# Macro Shock Radar: {p.name}", "",
             f"*{p.description}*  ", f"Data as of **{as_of}** ({source} feeds) · "
             f"Net margin impact of current moves: **{net:+.1f} pp** on a "
             f"{p.operating_margin:.0%} operating margin", ""]
    if not alerts:
        lines.append("✅ No alerts at or above your notification level. Nothing needs action.")
        return "\n".join(lines)
    lines += ["| Priority | Alert | Margin impact |", "|---|---|---:|"]
    for a in alerts:
        imp = f"{a.margin_impact_pp:+.1f} pp" if a.kind != "opportunity" else "upside"
        lines.append(f"| {ICON[a.priority]} {a.priority} | {a.title} | {imp} |")
    for i, a in enumerate(alerts, 1):
        lines += ["", f"## {i}. {ICON[a.priority]} {a.title}", "",
                  f"**What happened.** {a.what_happened}", "",
                  f"**Why it matters to you.** {a.why_it_matters}", "", "**Suggested actions**"]
        lines += [f"- {x}" for x in a.actions]
    lines += ["", "---", "*Automated analysis, not financial advice. Impacts are first-round "
              "estimates from your profile's cost shares and pass-through.*"]
    return "\n".join(lines)


def polish_with_claude(markdown: str, model: str | None = None) -> str:
    """Optional: rewrite the brief as a 5-line CEO summary on top. Needs ANTHROPIC_API_KEY."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return markdown
    try:
        import anthropic
    except ImportError:
        return markdown
    client = anthropic.Anthropic(api_key=key)
    msg = client.messages.create(
        model=model or os.environ.get("RADAR_MODEL", "claude-sonnet-5-5"),
        max_tokens=600,
        messages=[{"role": "user", "content":
                   "You are a CFO's analyst. Write a 5-bullet executive summary (plain English, "
                   "most urgent first, no new numbers beyond those given) of this risk brief:\n\n"
                   + markdown}],
    )
    summary = msg.content[0].text.strip()
    return "## Executive summary (AI)\n\n" + summary + "\n\n" + markdown
