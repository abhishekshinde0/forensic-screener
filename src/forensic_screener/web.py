"""Results as plain data for the web page. The browser and the scheduled build both call this."""

import io
from statistics import median

import pandas as pd

from .loader import from_csv
from .memo import template_memo
from .metrics import LABELS, screen


def analyse(table: pd.DataFrame, name: str, year: int | None = None) -> dict:
    year = year or max(table.columns)
    measures = screen(table, year)
    return {
        "name": name, "year": int(year), "years": [int(y) for y in table.columns if y - 1 in table.columns],
        "measures": [{"key": m.key, "label": m.label, "value": m.value, "shown": m.shown, "flag": m.flag, "reading": m.reading} for m in measures],
        "memo": template_memo(name, year, measures),
        "table": {"years": [int(y) for y in table.columns],
                  "labels": LABELS,
                  "rows": [[k, *(None if pd.isna(v) else float(v) for v in row)] for k, row in zip(table.index, table.to_numpy())]},
    }


def from_upload(text: str, name: str, year: int | None = None) -> dict:
    raw = pd.read_csv(io.StringIO(text.lstrip("\ufeff")), dtype=str)
    raw.columns = [str(c).strip().lower() for c in raw.columns]
    if "line_item" not in raw:
        raise ValueError("The first column must be named line_item. The blank template shows the required layout.")
    raw["line_item"] = raw["line_item"].str.strip().str.lower()
    extra = [c for c in raw.columns if c != "line_item" and not c.isdigit()]
    if extra:
        raise ValueError(f"All other columns must be financial years, such as 2025. Columns found: {', '.join(extra)}")
    for c in raw.columns.drop("line_item"):
        text_values = raw[c].str.replace(",", "").str.strip().str.replace(r"^\((.*)\)$", r"-\1", regex=True)  # (120) means minus 120
        numbers = pd.to_numeric(text_values, errors="coerce")
        bad = raw.loc[numbers.isna() & text_values.fillna("").ne(""), "line_item"]
        if len(bad):
            raise ValueError(f"{bad.iloc[0]} for {c} is not a number. Leave the value blank if it is not disclosed.")
        raw[c] = numbers
    return analyse(from_csv(io.StringIO(raw.to_csv(index=False))), name, year)


def group_summary(results: list[dict]) -> list[dict]:
    """How a group of companies scores on each measure, without saying which company is which."""
    out = []
    for key in [m["key"] for m in results[0]["measures"]]:
        got = [m for r in results for m in r["measures"] if m["key"] == key and m["value"] is not None]
        out.append({"key": key, "count": len(got), "flagged": sum(m["flag"] for m in got), "median": median(m["value"] for m in got) if got else None})
    return out
