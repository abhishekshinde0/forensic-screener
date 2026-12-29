"""Published earnings-quality measures. Formulas and sources are in docs/METHOD.md.

A measure that cannot be computed is returned as None with the reason. It is never
filled with a neutral value, because a silent default reads like a clean result.
"""

import math
from dataclasses import dataclass

import pandas as pd

BENEISH_CUTOFF = -1.78
ALTMAN_SAFE, ALTMAN_DISTRESS = 2.60, 1.10
ACCRUALS_CUTOFF = 0.10
LABELS = {
    "revenue": "Revenue", "cogs": "Cost of goods sold", "sga": "SG&A", "depreciation": "Depreciation", "ebit": "EBIT",
    "net_income": "Net profit", "cfo": "Operating cash flow", "receivables": "Receivables", "current_assets": "Current assets",
    "ppe_net": "Net property, plant and equipment", "total_assets": "Total assets", "current_liabilities": "Current liabilities",
    "long_term_debt": "Long-term debt", "total_liabilities": "Total liabilities", "retained_earnings": "Retained earnings",
    "equity": "Shareholders' equity", "shares_outstanding": "Shares outstanding",
}


@dataclass
class Measure:
    key: str
    label: str
    value: float | None
    flag: bool | None  # True = needs attention, False = no flag, None = not computed
    reading: str
    unit: str = "ratio"  # ratio | percent | count

    @property
    def shown(self) -> str:
        if self.value is None:
            return "not computed"
        if self.unit == "percent":
            return f"{self.value * 100:.1f}%"
        return f"{self.value:.0f}" if self.unit == "count" else f"{self.value:.2f}"


class NotComputable(Exception):
    pass


def _get(year: pd.Series, *fields: str) -> list[float]:
    absent = [f for f in fields if pd.isna(year[f])]
    if absent:
        raise NotComputable(f"{', '.join(LABELS[f] for f in absent)} not disclosed for {year.name}")
    return [float(year[f]) for f in fields]


def _div(a: float, b: float, what: str) -> float:
    if b == 0:
        raise NotComputable(f"{what} is zero")
    return a / b


def beneish_components(now: pd.Series, prior: pd.Series) -> dict[str, float]:
    def parts(y):
        rev, cogs, sga, dep, rec, ca, ppe, ta, cl, ltd = _get(
            y, "revenue", "cogs", "sga", "depreciation", "receivables",
            "current_assets", "ppe_net", "total_assets", "current_liabilities", "long_term_debt",
        )
        return {
            "rev": rev,
            "receivable_days": _div(rec, rev, "Revenue"),
            "gross_margin": _div(rev - cogs, rev, "Revenue"),
            "soft_assets": 1 - _div(ca + ppe, ta, "Total assets"),
            "dep_rate": _div(dep, dep + ppe, "Depreciation plus PPE"),
            "sga_ratio": _div(sga, rev, "Revenue"),
            "leverage": _div(ltd + cl, ta, "Total assets"),
        }

    t, p = parts(now), parts(prior)
    ni, cfo, ta = _get(now, "net_income", "cfo", "total_assets")
    return {
        "DSRI": _div(t["receivable_days"], p["receivable_days"], "Prior receivables"),
        "GMI": _div(p["gross_margin"], t["gross_margin"], "Gross margin"),
        "AQI": _div(t["soft_assets"], p["soft_assets"], "Prior soft assets"),
        "SGI": _div(t["rev"], p["rev"], "Prior revenue"),
        "DEPI": _div(p["dep_rate"], t["dep_rate"], "Depreciation rate"),
        "SGAI": _div(t["sga_ratio"], p["sga_ratio"], "Prior SG&A"),
        "LVGI": _div(t["leverage"], p["leverage"], "Prior leverage"),
        "TATA": (ni - cfo) / ta,
    }


def beneish(now, prior) -> float:
    c = beneish_components(now, prior)
    return (
        -4.84 + 0.920 * c["DSRI"] + 0.528 * c["GMI"] + 0.404 * c["AQI"] + 0.892 * c["SGI"]
        + 0.115 * c["DEPI"] - 0.172 * c["SGAI"] + 4.679 * c["TATA"] - 0.327 * c["LVGI"]
    )


def altman_z2(now) -> float:
    ca, cl, ta, re, ebit, eq, tl = _get(
        now, "current_assets", "current_liabilities", "total_assets",
        "retained_earnings", "ebit", "equity", "total_liabilities",
    )
    if ta == 0:
        raise NotComputable("Total assets is zero")
    return 6.56 * (ca - cl) / ta + 3.26 * re / ta + 6.72 * ebit / ta + 1.05 * _div(eq, tl, "Total liabilities")


def piotroski_signals(now, prior) -> dict[str, bool]:
    def parts(y):
        rev, cogs, ni, cfo, ta, ltd, ca, cl, sh = _get(
            y, "revenue", "cogs", "net_income", "cfo", "total_assets",
            "long_term_debt", "current_assets", "current_liabilities", "shares_outstanding",
        )
        return {
            "roa": _div(ni, ta, "Total assets"), "cfo": cfo / ta, "lev": ltd / ta,
            "liq": _div(ca, cl, "Current liabilities"), "shares": sh,
            "gm": _div(rev - cogs, rev, "Revenue"), "turn": rev / ta,
        }

    t, p = parts(now), parts(prior)
    return {
        "positive return on assets": t["roa"] > 0,
        "positive operating cash flow": t["cfo"] > 0,
        "return on assets improved": t["roa"] > p["roa"],
        "cash flow exceeds profit": t["cfo"] > t["roa"],
        "leverage did not rise": t["lev"] <= p["lev"],
        "current ratio improved": t["liq"] > p["liq"],
        "no new shares issued": t["shares"] <= p["shares"],
        "gross margin improved": t["gm"] > p["gm"],
        "asset turnover improved": t["turn"] > p["turn"],
    }


def accruals(now, prior) -> float:
    ni, cfo, ta = _get(now, "net_income", "cfo", "total_assets")
    (ta0,) = _get(prior, "total_assets")
    return _div(ni - cfo, (ta + ta0) / 2, "Average total assets")


def cash_conversion(now, _prior) -> float:
    ni, cfo = _get(now, "net_income", "cfo")
    if ni <= 0:
        raise NotComputable("Net profit is not positive")
    return cfo / ni


def receivables_gap(now, prior) -> float:
    """Growth in receivables minus growth in revenue."""
    r1, s1 = _get(now, "receivables", "revenue")
    r0, s0 = _get(prior, "receivables", "revenue")
    return _div(r1, r0, "Prior receivables") - _div(s1, s0, "Prior revenue")


def screen(table: pd.DataFrame, year: int | None = None) -> list[Measure]:
    """Run every measure for one year against the year before it."""
    year = year or max(table.columns)
    if year not in table.columns or year - 1 not in table.columns:
        raise ValueError(f"Figures are required for both {year} and {year - 1}.")
    now, prior = table[year], table[year - 1]
    if now[["current_assets", "current_liabilities"]].isna().all():
        raise ValueError("Current assets and current liabilities are not available. The measures are not designed for banks, "
                         "NBFCs, insurers or other financial companies.")

    def altman_reading(v):
        if v > ALTMAN_SAFE:
            return "Safe zone"
        return "Distress zone" if v < ALTMAN_DISTRESS else "Grey zone"

    plan = [
        ("beneish_m", "Beneish M-score", beneish, "ratio", lambda v: v > BENEISH_CUTOFF,
         lambda v: "Above the manipulation threshold" if v > BENEISH_CUTOFF else "Below the manipulation threshold"),
        ("altman_z", "Altman Z''-score", lambda n, p: altman_z2(n), "ratio",
         lambda v: v < ALTMAN_SAFE, altman_reading),
        ("piotroski_f", "Piotroski F-score (out of 9)", lambda n, p: sum(piotroski_signals(n, p).values()),
         "count", lambda v: v <= 3, lambda v: "Weak financial position" if v <= 3 else "Strong financial position" if v >= 7 else "Moderate financial position"),
        ("accruals", "Accruals to average assets", accruals, "percent", lambda v: v > ACCRUALS_CUTOFF,
         lambda v: "Net profit substantially exceeds operating cash flow" if v > ACCRUALS_CUTOFF else "Within the screening threshold"),
        ("cash_conversion", "Operating cash flow to net profit", cash_conversion, "ratio", lambda v: v < 0.8,
         lambda v: "Low cash conversion" if v < 0.8 else "Adequate cash conversion"),
        ("receivables_gap", "Receivables growth less revenue growth", receivables_gap, "percent",
         lambda v: v > 0.10,
         lambda v: "Receivables growth exceeds revenue growth" if v > 0.10 else "Within the screening threshold"),
    ]
    out = []
    for key, label, fn, unit, is_flag, read in plan:
        try:
            v = float(fn(now, prior))
            if not math.isfinite(v):
                raise NotComputable("The result is not a finite number")
            out.append(Measure(key, label, v, bool(is_flag(v)), read(v), unit))
        except NotComputable as why:
            out.append(Measure(key, label, None, None, str(why), unit))
    return out
