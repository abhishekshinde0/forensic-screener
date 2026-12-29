# Forensic screener

Reads a listed company's annual accounts, runs six published earnings-quality checks, and writes a short memo on what to question. Claude can write the memo, but it is not allowed to type a number.

**[Open the live page](https://abhishekshinde0.github.io/forensic-screener/)** to screen your own figures from a CSV and compare them with a group of large Indian companies. Your file is processed inside your browser and is not sent anywhere. The AI memo is not part of the page.

```
$ forensic-screener --csv examples/sample_company.csv --name "Sample company"

Sample company, year ended 2025

  FLAG Beneish M-score                                 -1.28  above the manipulation cut-off
  ok   Altman Z''-score                                 4.54  safe zone
  ok   Piotroski F-score (out of 9)                        4  middling
  FLAG Accruals / average assets                       13.4%  profit is running well ahead of cash
  FLAG Operating cash flow / net profit                 0.12  weak cash backing
  FLAG Receivables growth minus revenue growth         52.1%  receivables are outrunning sales
```

The sample company is invented. Its 2025 figures were written to show sales booked faster than cash comes in.

## Why the model cannot type a number

In finance, one wrong figure costs you the reader. So the work is split:

1. Code computes every measure.
2. Claude receives the results and drafts the memo with placeholders such as `{{beneish_m}}`.
3. Code rejects a draft that contains any digit, a number in words, or an unknown placeholder. Claude gets the reason and one more try.
4. Code fills in the values. If both drafts fail, a plain template memo is used.

This stops invented figures. It does not stop a badly worded sentence around a correct figure, so a person should still read the memo.

## Run it

```
pip install -e ".[live]"
forensic-screener --ticker MARUTI.NS                        # any non-financial company on Yahoo Finance
forensic-screener --csv examples/sample_company.csv
streamlit run app.py                                        # browser version: pip install -e ".[app]"
```

For the AI memo, `pip install -e ".[ai]"`, sign in with `ant auth login` or set `ANTHROPIC_API_KEY` ([setup](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart)), and add `--ai`. It is a paid API call. Everything else is free.

## Decisions worth questioning

- **Missing figures stay missing.** If SG&A is not disclosed, the M-score says "not computed" and why. Many screeners fill in a neutral value, which reads like a clean result.
- **Banks, NBFCs and insurers are refused.** These measures assume current assets and gross margin.
- **A flag is a question, not a finding.** Fast growth, an acquisition or a new accounting standard can all trip these checks.

## Limits

- Yahoo Finance is a convenience source with its own classification of line items. Check anything that matters against the annual report.
- The cut-offs come from US studies, some decades old. They have not been recalibrated for Indian companies.
- The live Claude call is not covered by the tests. The checks on its drafts are.

Formulas and sources: [docs/METHOD.md](docs/METHOD.md). Tests: `pip install -e ".[dev]" && pytest`.

Built by Abhishek Shinde with AI coding assistance (Claude). Not investment advice.
