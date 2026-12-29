import json
from pathlib import Path

import pytest

from forensic_screener.web import from_upload, group_summary

SAMPLE = (Path(__file__).parent.parent / "examples" / "sample_company.csv").read_text()


def test_upload_matches_the_published_example():
    got = from_upload(SAMPLE, "Sample")
    json.dumps(got, allow_nan=False)
    assert {m["key"]: m["shown"] for m in got["measures"]}["beneish_m"] == "-1.28"
    assert sum(bool(m["flag"]) for m in got["measures"]) == 4


def test_commas_brackets_and_blanks():
    text = SAMPLE.replace("revenue,1000,1120,1400", 'Revenue,"1,000","1,120","1,400"').replace("net_income,130,146,190", "net_income,130,146,(190)").replace("sga,150,165,190", "sga,150,165,")
    m = {x["key"]: x for x in from_upload(text, "x")["measures"]}
    assert m["beneish_m"]["value"] is None and m["accruals"]["value"] < 0 and m["receivables_gap"]["shown"] == "52.1%"


@pytest.mark.parametrize("text,message", [("a,2024,2025\n", "line_item"), ("line_item,FY25\nrevenue,1\n", "year"), (SAMPLE.replace("1400", "n/a?"), "not a number"), ("line_item,2024,2025\nrevenue,1,2\n", "Missing line items")])
def test_unusable_files_are_explained(text, message):
    with pytest.raises(ValueError, match=message):
        from_upload(text, "x")


def test_group_summary_never_names_a_company():
    r = from_upload(SAMPLE, "Secret Ltd")
    s = group_summary([r, r])
    assert s[0]["count"] == 2 and "Secret" not in json.dumps(s)
