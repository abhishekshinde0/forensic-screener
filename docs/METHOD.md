# Method

`t` is the year screened, `t-1` the year before. All balances are year-end.

| Measure | Formula | Flag when |
|---|---|---|
| Beneish M | -4.84 + 0.920 DSRI + 0.528 GMI + 0.404 AQI + 0.892 SGI + 0.115 DEPI - 0.172 SGAI + 4.679 TATA - 0.327 LVGI | above -1.78 |
| Altman Z'' | 6.56 working capital/assets + 3.26 retained earnings/assets + 6.72 EBIT/assets + 1.05 book equity/liabilities | 2.60 or below; distress under 1.10 |
| Piotroski F | nine yes/no signals on profit, funding and efficiency | 3 or below |
| Accruals | (net profit - operating cash flow) / average assets | above 10% |
| Cash conversion | operating cash flow / net profit | below 0.8 |
| Receivables gap | receivables growth - revenue growth | above 10 points |

## Beneish components

| | Meaning | Formula |
|---|---|---|
| DSRI | receivables against sales | (receivables/revenue) t over t-1 |
| GMI | margin slipping | gross margin t-1 over t |
| AQI | soft assets growing | (1 - (current assets + PPE)/assets) t over t-1 |
| SGI | sales growth | revenue t over t-1 |
| DEPI | depreciation slowing | depreciation/(depreciation + PPE), t-1 over t |
| SGAI | overheads | (SG&A/revenue) t over t-1 |
| LVGI | leverage | ((long-term debt + current liabilities)/assets) t over t-1 |
| TATA | profit not backed by cash | (net profit - operating cash flow)/assets |

## Choices made here

- TATA uses the cash flow statement. The 1999 paper derived accruals from balance sheet changes.
- Piotroski used opening assets for some ratios. Year-end assets are used here so that two years of data are enough.
- Lease liabilities count as debt, following Ind AS 116.
- The limits for accruals, cash conversion and the receivables gap are screening judgements, not published cut-offs.

## Sources

- Beneish, M. D. (1999). The Detection of Earnings Manipulation. *Financial Analysts Journal*.
- Altman, E. I. The Z''-score variant for non-manufacturers and emerging markets.
- Piotroski, J. D. (2000). Value Investing. *Journal of Accounting Research*.
- Sloan, R. G. (1996). Do Stock Prices Fully Reflect Information in Accruals and Cash Flows about Future Earnings? *The Accounting Review*.
