import argparse
import sys

from .loader import from_csv, from_yahoo
from .memo import ai_memo, template_memo
from .metrics import screen


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Earnings-quality screen for one company.")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--csv", help="CSV of line items by year (see examples/)")
    src.add_argument("--ticker", help="Yahoo Finance ticker, e.g. MARUTI.NS")
    p.add_argument("--name", help="company name to show")
    p.add_argument("--year", type=int, help="year to screen (default: latest)")
    p.add_argument("--ai", action="store_true", help="draft the memo with a language model (requires paid API access)")
    a = p.parse_args(argv)
    try:
        table = from_csv(a.csv) if a.csv else from_yahoo(a.ticker)
        year = a.year or max(table.columns)
        measures = screen(table, year)
    except (ValueError, OSError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    name = a.name or a.ticker or "The company"
    width = max(len(m.label) for m in measures)
    print(f"\n{name}, year ended {year}\n")
    for m in measures:
        mark = {True: "FLAG", False: "ok", None: "-"}[m.flag]
        print(f"  {mark:<5}{m.label:<{width}}  {m.shown:>12}  {m.reading}")
    print()
    if a.ai:
        memo, log = ai_memo(name, year, measures)
        print(memo, "\n\n[" + " | ".join(log) + "]")
    else:
        print(template_memo(name, year, measures))
    return 0


if __name__ == "__main__":
    sys.exit(main())
