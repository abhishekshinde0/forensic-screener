from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_sample_company_renders():
    app = AppTest.from_file(str(Path(__file__).parent.parent / "app.py"), default_timeout=30).run()
    assert not app.exception and not app.error
    assert "Flag" in set(app.dataframe[0].value["Result"])
