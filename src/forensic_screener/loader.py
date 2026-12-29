"""Get two or more years of financial statements into one table: line items by year."""

from pathlib import Path

import pandas as pd

FIELDS = [
    "revenue", "cogs", "sga", "depreciation", "ebit", "net_income", "cfo",
    "receivables", "current_assets", "ppe_net", "total_assets",
    "current_liabilities", "long_term_debt", "total_liabilities",
    "retained_earnings", "equity", "shares_outstanding",
]

# Yahoo Finance label(s) for each field, first match with a value wins.
YAHOO = {
    "revenue": ("income_stmt", ["Total Revenue", "Operating Revenue"]),
    "cogs": ("income_stmt", ["Cost Of Revenue", "Reconciled Cost Of Revenue"]),
    "sga": ("income_stmt", ["Selling General And Administration"]),
    "depreciation": ("income_stmt", ["Reconciled Depreciation"]),
    "ebit": ("income_stmt", ["EBIT"]),
    "net_income": ("income_stmt", ["Net Income"]),
    "cfo": ("cashflow", ["Operating Cash Flow"]),
    "receivables": ("balance_sheet", ["Accounts Receivable", "Receivables"]),
    "current_assets": ("balance_sheet", ["Current Assets"]),
    "ppe_net": ("balance_sheet", ["Net PPE"]),
    "total_assets": ("balance_sheet", ["Total Assets"]),
    "current_liabilities": ("balance_sheet", ["Current Liabilities"]),
    # Lease liabilities are included, so companies are treated alike under Ind AS 116.
    "long_term_debt": ("balance_sheet", ["Long Term Debt And Capital Lease Obligation", "Long Term Debt"]),
    "total_liabilities": ("balance_sheet", ["Total Liabilities Net Minority Interest"]),
    "retained_earnings": ("balance_sheet", ["Retained Earnings"]),
    "equity": ("balance_sheet", ["Stockholders Equity"]),
    "shares_outstanding": ("balance_sheet", ["Ordinary Shares Number", "Share Issued"]),
}


def _check(table: pd.DataFrame) -> pd.DataFrame:
    missing = [f for f in FIELDS if f not in table.index]
    if missing:
        raise ValueError(f"Missing line items: {', '.join(missing)}. Leave the value blank if a figure is not disclosed.")
    if table.shape[1] < 2:
        raise ValueError("At least two years of figures are required.")
    table = table.loc[FIELDS].astype(float)
    table.columns = [int(c) for c in table.columns]
    if table.columns.duplicated().any():
        raise ValueError("The file contains duplicate years.")
    return table.sort_index(axis=1)


def from_csv(source: str | Path) -> pd.DataFrame:
    """Read a CSV with a `line_item` column and one column per year."""
    return _check(pd.read_csv(source).set_index("line_item"))


def from_yahoo(ticker: str) -> pd.DataFrame:
    """Fetch annual statements, e.g. MARUTI.NS. The year is the year the period ends."""
    import yfinance as yf

    company = yf.Ticker(ticker)
    statements = {n: getattr(company, n) for n in ("income_stmt", "balance_sheet", "cashflow")}
    if any(s is None or s.empty for s in statements.values()):
        raise ValueError(f"No annual statements found for {ticker}.")
    rows = {}
    for field, (statement, labels) in YAHOO.items():
        frame = statements[statement]
        series = pd.Series(index=frame.columns, dtype=float)
        for label in labels:
            if label in frame.index:
                series = series.combine_first(frame.loc[label].astype(float))
        rows[field] = {pd.Timestamp(c).year: v for c, v in series.items()}
    table = pd.DataFrame(rows).T
    # Yahoo often carries an empty oldest year.
    return _check(table.loc[:, table.loc["total_assets"].notna()])
