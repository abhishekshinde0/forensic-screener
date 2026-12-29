"""Write the memo. Code owns every number; the model only writes the words around them.

The model is given the measures and must refer to a value as {{key}}. Any digit or
spelled-out number in its draft, and any unknown key, rejects the draft. Values are put in
afterwards, by code. If no draft passes, a plain template memo is used instead.
"""

import json
import re

from .metrics import Measure

MODEL = "claude-opus-5-6"
PLACEHOLDER = re.compile(r"\{\{\s*([a-z_]+)\s*\}\}")
NUMBER_WORDS = re.compile(
    r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|fifty|sixty|"
    r"seventy|eighty|ninety|hundred|thousand|lakh|crore|million|billion|half|double|doubled|triple|tripled|"
    r"twice|thrice|per ?cent)\b", re.I)

SYSTEM = """You write a short earnings-quality memo for a credit or equity analyst.

You receive computed measures as JSON. Rules:
- Refer to a value only by its placeholder, for example {{beneish_m}}. Never write a digit or a number in words. Code inserts the values.
- Use {{company}} for the name and {{year}} for the year.
- Use only the readings supplied. Do not add facts about the company, its industry or its management.
- A flag is a reason to ask a question. Never say or imply that the company has committed fraud.
- Say plainly which measures could not be computed.
- Plain prose, under 200 words in 3 short paragraphs: what the screen shows, what could explain it innocently, and what to ask for next. No headings, no lists."""


class DraftRejected(Exception):
    pass


def facts(company: str, year: int, measures: list[Measure]) -> dict[str, str]:
    values = {m.key: m.shown for m in measures if m.value is not None}
    return {"company": company, "year": str(year), **values}


def check_draft(draft: str, allowed: dict[str, str]) -> list[str]:
    """Return the reasons a draft is unacceptable. Empty means it may be used."""
    problems = [f"unknown placeholder {k}" for k in PLACEHOLDER.findall(draft) if k not in allowed]
    bare = PLACEHOLDER.sub("", draft)
    problems += [f"number typed by the model: {n}" for n in re.findall(r"\d[\d.,]*%?", bare)]
    problems += [f"number in words: {w}" for w in NUMBER_WORDS.findall(bare)]
    if "{{" in bare or "}}" in bare:
        problems.append("malformed placeholder")
    if not draft.strip():
        problems.append("empty draft")
    return problems


def fill(draft: str, allowed: dict[str, str]) -> str:
    problems = check_draft(draft, allowed)
    if problems:
        raise DraftRejected("; ".join(problems))
    return PLACEHOLDER.sub(lambda m: allowed[m.group(1)], draft).strip()


def template_memo(company: str, year: int, measures: list[Measure]) -> str:
    flagged = [m for m in measures if m.flag]
    blank = [m for m in measures if m.value is None]
    done = len(measures) - len(blank)
    lines = [f"{company}, {year}: {len(flagged)} of {done} computed measures were flagged."]
    lines += [f"- {m.label}: {m.shown}. {m.reading}." for m in flagged]
    if blank:
        lines.append("The following measures could not be computed: " + "; ".join(f"{m.label} ({m.reading})" for m in blank) + ".")
    lines.append("A flag indicates an area for further enquiry and is not a finding of misstatement.")
    return "\n".join(lines)


def ask_claude(prompt: str) -> str:
    """One API call. Credentials come from the environment."""
    import anthropic

    response = anthropic.Anthropic().beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        output_config={"effort": "medium"},
        # If a safety classifier declines, the API retries on a fallback model.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        messages=[{"role": "user", "content": prompt}],
    )
    if response.stop_reason != "end_turn":
        raise DraftRejected(f"model stopped early: {response.stop_reason}")
    return "".join(b.text for b in response.content if b.type == "text")


def ai_memo(company: str, year: int, measures: list[Measure], ask=ask_claude, attempts: int = 2):
    """Return (memo, log). Falls back to the template if every draft is rejected."""
    allowed = facts(company, year, measures)
    payload = [
        {"placeholder": f"{{{{{m.key}}}}}" if m.value is not None else None, "measure": m.label,
         "value": m.shown, "flagged": m.flag, "reading": m.reading}
        for m in measures
    ]
    prompt = json.dumps(payload, indent=1)
    log = []
    for n in range(1, attempts + 1):
        note = f"\n\nYour previous draft was rejected: {log[-1]}. Write it again." if log else ""
        try:
            memo = fill(ask(prompt + note), allowed)
            log.append(f"draft {n} accepted")
            return memo, log
        except DraftRejected as why:
            log.append(f"draft {n} rejected: {why}")
    log.append("template memo used")
    return template_memo(company, year, measures), log
