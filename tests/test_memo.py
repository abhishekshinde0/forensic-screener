from pathlib import Path

import pytest

from forensic_screener.loader import from_csv
from forensic_screener.memo import ai_memo, check_draft, facts
from forensic_screener.metrics import screen

SAMPLE = Path(__file__).parent.parent / "examples" / "sample_company.csv"
MEASURES = screen(from_csv(SAMPLE))
ALLOWED = facts("Sample", 2025, MEASURES)


@pytest.mark.parametrize("draft", [
    "The M-score is -1.05.",
    "Margins fell 12%.",
    "Three of the measures raise a flag.",
    "Receivables nearly doubled.",
    "The score is {{made_up}}.",
    "The score is {{beneish_m}.",
    "",
])
def test_bad_drafts_are_rejected(draft):
    assert check_draft(draft, ALLOWED)


def test_good_draft_gets_the_computed_value():
    memo, log = ai_memo("Sample", 2025, MEASURES, ask=lambda p: "{{company}} scores {{beneish_m}} for {{year}}.")
    assert memo == f"Sample scores {ALLOWED['beneish_m']} for 2025."
    assert log == ["draft 1 accepted"]


def test_second_attempt_is_told_why_the_first_failed():
    prompts = []

    def ask(prompt):
        prompts.append(prompt)
        return "It is 99." if len(prompts) == 1 else "It is {{beneish_m}}."

    memo, log = ai_memo("Sample", 2025, MEASURES, ask=ask)
    assert "number typed by the model: 99" in prompts[1]
    assert "99" not in memo and log[-1] == "draft 2 accepted"


def test_template_is_used_when_every_draft_fails():
    memo, log = ai_memo("Sample", 2025, MEASURES, ask=lambda p: "Profit was 42 crore.")
    assert "42" not in memo and log[-1] == "template memo used"
