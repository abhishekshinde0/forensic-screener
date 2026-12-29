# Forensic Screener

Forensic Screener assesses the earnings quality of a listed company using six established measures applied to its annual financial statements. It reports the result of each measure and prepares a short memo identifying areas for further enquiry.

**[Open the dashboard](https://abhishekshinde0.github.io/forensic-screener/)**

The dashboard compares a company with a peer group of large listed Indian companies. Users can screen their own figures from a CSV file, which is processed in the browser and is not uploaded to a server. Peer group results are published in aggregate, and individual companies are not identified.

```
$ forensic-screener --csv examples/sample_company.csv --name "Sample company"

Sample company, year ended 2025

  FLAG Beneish M-score                                -1.28  Above the manipulation threshold
  ok   Altman Z''-score                                4.54  Safe zone
  ok   Piotroski F-score (out of 9)                       4  Moderate financial position
  FLAG Accruals to average assets                     13.4%  Net profit substantially exceeds operating cash flow
  FLAG Operating cash flow to net profit               0.12  Low cash conversion
  FLAG Receivables growth less revenue growth         52.1%  Receivables growth exceeds revenue growth
```

The sample company is illustrative. Its 2025 figures represent a case in which revenue is recognised faster than cash is collected.

## Usage

```
pip install -e ".[live]"
forensic-screener --ticker MARUTI.NS                        # non-financial companies available on Yahoo Finance
forensic-screener --csv examples/sample_company.csv
streamlit run app.py                                        # requires pip install -e ".[app]"
```

## Optional memo drafting

The command-line tool can draft the memo with a language model through the Claude API. The model is not permitted to state figures:

1. The program computes every measure.
2. The model receives the results and drafts the memo with placeholders such as `{{beneish_m}}`.
3. The program rejects any draft that contains a digit, a number in words or an unknown placeholder. One further attempt is permitted.
4. The program inserts the computed values. If both drafts are rejected, a standard template is used.

This control prevents incorrect figures but does not verify the surrounding text. The memo should be reviewed before use.

To enable the feature, install `pip install -e ".[ai]"`, sign in with `ant auth login` or set `ANTHROPIC_API_KEY` ([setup guide](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart)), and add `--ai`. API usage is charged by the provider. All other features are free of charge.

## Basis of preparation

- **Missing data.** If a required figure is not disclosed, the measure is reported as not computed and the reason is stated. No substitute value is used.
- **Financial companies.** Banks, NBFCs and insurers are excluded because the measures rely on current assets and gross margin.
- **Interpretation.** A flag indicates an area for further enquiry and is not a finding of misstatement. Rapid growth, acquisitions and changes in accounting standards may each result in a flag.

## Limitations

- Yahoo Finance applies its own classification of line items. Material figures should be verified against the annual report.
- The published thresholds were derived largely from US companies and have not been recalibrated for India.
- The automated tests cover the controls applied to drafted memos but do not cover the live API call.

Formulas and sources are documented in [docs/METHOD.md](docs/METHOD.md). Run the tests with `pip install -e ".[dev]" && pytest`.

## Author

Abhishek Shinde

This project is provided for informational purposes only and does not constitute investment advice.
