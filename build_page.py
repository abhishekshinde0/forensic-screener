"""Screen a group of large Indian companies and write docs/data.js. Run every weekday by GitHub Actions.

Only group totals are published. A flag invites a question; attached to a name on a web page it
would read as an accusation, so no company's result is saved, printed or shown.
"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))

from forensic_screener.loader import from_csv, from_yahoo  # noqa: E402
from forensic_screener.web import analyse, group_summary  # noqa: E402

# Large listed Indian companies outside banking, lending and insurance.
GROUP = """RELIANCE TCS INFY HCLTECH WIPRO TECHM BHARTIARTL ITC HINDUNILVR NESTLEIND BRITANNIA TATACONSUM ASIANPAINT TITAN TRENT
MARUTI M&M EICHERMOT BAJAJ-AUTO HEROMOTOCO SUNPHARMA CIPLA DRREDDY APOLLOHOSP LT ULTRACEMCO GRASIM JSWSTEEL TATASTEEL HINDALCO
NTPC POWERGRID ONGC COALINDIA BPCL ADANIPORTS ADANIENT BEL DIVISLAB PIDILITIND""".split()


def one(symbol: str) -> dict | None:
    try:
        return analyse(from_yahoo(f"{symbol}.NS"), "")
    except Exception:  # one company's missing statements must not stop the rest
        return None


def main() -> None:
    with ThreadPoolExecutor(4) as pool:
        done = [r for r in pool.map(one, GROUP) if r]
    print(f"{len(done)} of {len(GROUP)} companies screened")
    if len(done) < 0.75 * len(GROUP):
        raise RuntimeError("too few companies came back, so the published page is left as it was")
    package, sample = HERE / "src" / "forensic_screener", HERE / "examples" / "sample_company.csv"
    data = {
        "built": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sample": analyse(from_csv(sample), "Sample company"), "sample_csv": sample.read_text(encoding="utf-8"),
        "group": {"companies": len(done), "years": sorted({r["year"] for r in done}), "measures": group_summary(done)},
        "sources": {f"forensic_screener/{f.name}": f.read_text(encoding="utf-8") for f in sorted(package.glob("*.py"))},
    }
    (HERE / "docs" / "data.js").write_text(f"window.DATA={json.dumps(data, allow_nan=False, separators=(',', ':'))};\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
