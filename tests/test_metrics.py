from pathlib import Path

import pytest

from forensic_screener.loader import from_csv
from forensic_screener.metrics import beneish_components, piotroski_signals, screen

SAMPLE = Path(__file__).parent.parent / "examples" / "sample_company.csv"


@pytest.fixture
def table():
    return from_csv(SAMPLE)


def by_key(table, year=None):
    return {m.key: m for m in screen(table, year)}


def test_unchanged_company_gives_the_textbook_beneish_value(table):
    # Every index is 1 and accruals are 0, so M is just the sum of the coefficients.
    table[2024] = table[2023]
    table.loc["cfo", 2024] = table.loc["net_income", 2024]
    expected = -4.84 + 0.920 + 0.528 + 0.404 + 0.892 + 0.115 - 0.172 - 0.327
    assert by_key(table, 2024)["beneish_m"].value == pytest.approx(expected)


def test_components_by_hand(table):
    c = beneish_components(table[2025], table[2024])
    assert c["DSRI"] == pytest.approx((310 / 1400) / (175 / 1120))
    assert c["GMI"] == pytest.approx((440 / 1120) / (518 / 1400))
    assert c["AQI"] == pytest.approx((1 - 1140 / 1420) / (1 - 890 / 1090))
    assert c["DEPI"] == pytest.approx((52 / 472) / (48 / 498))
    assert c["TATA"] == pytest.approx(168 / 1420)


def test_altman_by_hand(table):
    x = 6.56 * 280 / 1420 + 3.26 * 450 / 1420 + 6.72 * 280 / 1420 + 1.05 * 650 / 770
    assert by_key(table)["altman_z"].value == pytest.approx(x)


def test_ratios_by_hand(table):
    m = by_key(table)
    assert m["accruals"].value == pytest.approx(168 / 1255)
    assert m["cash_conversion"].value == pytest.approx(22 / 190)
    assert m["receivables_gap"].value == pytest.approx(310 / 175 - 1400 / 1120)


def test_piotroski_has_nine_signals(table):
    s = piotroski_signals(table[2025], table[2024])
    assert len(s) == 9
    assert not s["cash flow exceeds profit"] and s["no new shares issued"]


def test_planted_problem_year_is_flagged_and_clean_year_is_not(table):
    bad, good = by_key(table, 2025), by_key(table, 2024)
    for key in ("beneish_m", "accruals", "cash_conversion", "receivables_gap"):
        assert bad[key].flag is True
        assert good[key].flag is False


def test_missing_figure_is_reported_not_defaulted(table):
    table.loc["sga", 2025] = None
    m = by_key(table)["beneish_m"]
    assert m.value is None and m.flag is None
    assert "SG&A not disclosed for 2025" in m.reading


def test_loss_year_has_no_cash_conversion(table):
    table.loc["net_income", 2025] = -10
    assert by_key(table)["cash_conversion"].value is None


def test_gap_in_years_is_refused(table):
    with pytest.raises(ValueError):
        screen(table.drop(columns=2024), 2025)


def test_bank_style_balance_sheet_is_refused(table):
    table.loc[["current_assets", "current_liabilities"]] = None
    with pytest.raises(ValueError, match="bank"):
        screen(table)
