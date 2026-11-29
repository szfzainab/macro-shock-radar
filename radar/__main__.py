"""CLI:  python -m radar --profile profiles/atlas_freight.yaml [--as-of 2022-03] [--offline] [--out brief.md]"""
import argparse
from pathlib import Path

import pandas as pd

from . import load_signals, BusinessProfile, scan, render_markdown
from .brief import polish_with_claude


def main() -> None:
    ap = argparse.ArgumentParser(description="Scan macro signals for one business profile.")
    ap.add_argument("--profile", required=True)
    ap.add_argument("--as-of", help="Backtest: run as if today were this month (YYYY-MM)")
    ap.add_argument("--offline", action="store_true", help="Use the bundled data snapshot")
    ap.add_argument("--ai", action="store_true", help="Add a Claude-written summary (needs ANTHROPIC_API_KEY)")
    ap.add_argument("--out", help="Write the brief to this Markdown file")
    a = ap.parse_args()

    p = BusinessProfile.from_yaml(a.profile)
    signals, source = load_signals(live=not a.offline)
    as_of = pd.Timestamp(a.as_of) if a.as_of else None
    alerts = scan(p, signals, as_of)
    stamp = (as_of or signals["oil_brent"].index[-1]).strftime("%b %Y")
    md = render_markdown(p, alerts, stamp, source if not as_of else "backtest")
    if a.ai:
        md = polish_with_claude(md)
    if a.out:
        Path(a.out).write_text(md)
    print(md)


if __name__ == "__main__":
    main()
