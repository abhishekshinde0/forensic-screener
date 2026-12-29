"""Browser version: streamlit run app.py"""

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))

from forensic_screener.loader import from_csv, from_yahoo  # noqa: E402
from forensic_screener.memo import template_memo  # noqa: E402
from forensic_screener.metrics import screen  # noqa: E402

st.set_page_config(page_title="Forensic screener")
st.title("Forensic screener")
st.write("Earnings-quality screening of annual financial statements using six established measures. A flag indicates an area for further enquiry and is not a finding of misstatement.")


@st.cache_data(ttl=86400, show_spinner="Fetching statements")
def fetch(ticker):
    return from_yahoo(ticker)


source = st.radio("Accounts", ["Sample company (illustrative)", "Listed company", "Upload CSV"], horizontal=True)
name, table = None, None
try:
    if source.startswith("Sample"):
        name, table = "Sample company", from_csv(ROOT / "examples" / "sample_company.csv")
    elif source == "Listed company":
        name = st.text_input("Yahoo Finance ticker", placeholder="MARUTI.NS").strip().upper()
        if name:
            table = fetch(name)
    else:
        upload = st.file_uploader("Line items by year", type="csv")
        if upload:
            name, table = upload.name, from_csv(upload)
    if table is not None:
        years = [y for y in sorted(table.columns, reverse=True) if y - 1 in table.columns]
        year = st.selectbox("Year ended", years)
        measures = screen(table, year)
        st.dataframe(
            pd.DataFrame([{"Result": {True: "Flag", False: "No flag", None: "Not computed"}[m.flag],
                           "Measure": m.label, "Value": m.shown, "Reading": m.reading} for m in measures]),
            hide_index=True, width="stretch")
        st.markdown(template_memo(name, year, measures))
        with st.expander("Figures used"):
            st.dataframe(table)
except Exception as e:  # shown to the visitor instead of a stack trace
    st.error(f"The company could not be screened. {e}")
