# Methodology

`t` denotes the financial year screened and `t-1` the preceding year. All balances are year-end figures.

| Measure | Formula | Flag when |
|---|---|---|
| Beneish M | -4.84 + 0.920 DSRI + 0.528 GMI + 0.404 AQI + 0.892 SGI + 0.115 DEPI - 0.172 SGAI + 4.679 TATA - 0.327 LVGI | above -1.78 |
| Altman Z'' | 6.56 working capital/assets + 3.26 retained earnings/assets + 6.72 EBIT/assets + 1.05 book equity/liabilities | 2.60 or below; distress under 1.10 |
| Piotroski F | nine binary signals covering profitability, funding and efficiency | 3 or below |
| Accruals | (net profit - operating cash flow) / average assets | above 10% |
| Cash conversion | operating cash flow / net profit | below 0.8 |
| Receivables gap | receivables growth - revenue growth | above 10 points |

## Beneish components

| | Meaning | Formula |
|---|---|---|
| DSRI | receivables relative to revenue | (receivables/revenue) t over t-1 |
| GMI | declining gross margin | gross margin t-1 over t |
| AQI | growth in non-current intangible and other assets | (1 - (current assets + PPE)/assets) t over t-1 |
| SGI | revenue growth | revenue t over t-1 |
| DEPI | declining depreciation rate | depreciation/(depreciation + PPE), t-1 over t |
| SGAI | overhead ratio | (SG&A/revenue) t over t-1 |
| LVGI | leverage | ((long-term debt + current liabilities)/assets) t over t-1 |
| TATA | accruals | (net profit - operating cash flow)/assets |

## Implementation choices

- TATA is calculated from the cash flow statement. The 1999 paper derived accruals from balance sheet changes.
- The original F-score uses opening assets for some ratios. Year-end assets are used so that two years of data are sufficient.
- Lease liabilities are treated as debt, consistent with Ind AS 116.
- The thresholds for accruals, cash conversion and the receivables gap are screening judgements and are not published cut-offs.

## Sources

- Beneish, M. D. (1999). The Detection of Earnings Manipulation. *Financial Analysts Journal*.
- Altman, E. I. The Z''-score variant for non-manufacturers and emerging markets.
- Piotroski, J. D. (2000). Value Investing. *Journal of Accounting Research*.
- Sloan, R. G. (1996). Do Stock Prices Fully Reflect Information in Accruals and Cash Flows about Future Earnings? *The Accounting Review*.
