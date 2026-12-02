# Online shop sales review

**For:** an owner who has two years of sales sitting in their shop system but never has time to look at it properly.

![Monthly sales chart](output/charts/monthly_sales.png)

## The problem

A UK online gift retailer has around a million lines of order data covering two years. The raw export mixes real sales with postage charges, fees, test products, cancelled orders and duplicate lines. Totals taken straight from it are wrong, and nobody has the time to untangle it.

## What I did

1. **Cleaned the data**, removing everything that isn't a real product sale:
   - postage and fees
   - Amazon charges
   - manual adjustments
   - test products
   - gift vouchers
   - duplicate lines
   - cancellations and returns

   I also caught two traps that would have skewed the results:
   - **The source file repeats nine days of orders** (1,088 invoices) because its two yearly sheets overlap.
   - **One 74,215-unit order was cancelled 16 minutes after it was placed.** Left in, it would have made a storage jar look like a top-5 product.
2. **Checked my work.** The sales I kept plus everything I removed adds back to the raw total to the penny. Each year's 12 monthly figures add up to that year's total. ([checks.md](output/checks.md))
3. **Built a one-page report** with four headline figures, three charts and plain-English findings. ([HTML](output/sales_report.html) · [PDF](output/sales_report.pdf))

## What it found (Dec 2010 – Nov 2011 vs the year before)

| | This year | Last year |
|---|---:|---:|
| Product sales | £9.38m (+1.8%) | £9.21m |
| Orders | 18,836 (−3.9%) | 19,599 |
| Average order | £498 (+5.9%) | £470 |

- **Very seasonal:** September to November brought in 38% of the year's sales, with November the peak.
- **Growth came from bigger orders, not more orders.** That's worth looking into before it shows up in sales.
- **Customers are concentrated:** the top 10% of identified customers made 60% of identified-customer sales. Products are not: the top 10 products made only 8%.
- **15% of sales have no customer ID**, which limits what customer reporting can show.

## The decisions it supports

- When to have stock and staff in place for the autumn peak (late August).
- Where to focus account management (the biggest wholesale customers).
- Whether to investigate the drop in order numbers.
- Whether to start recording a customer on every order.

## Run it yourself

```bash
pip install -r ../requirements.txt
python get_data.py          # downloads ~45 MB from UCI and combines the two sheets
python build_dashboard.py   # cleans, checks, writes charts, checks.md and the HTML report
python ../html_to_pdf.py output/sales_report.html   # optional PDF (needs Playwright + Chromium)
```

## Data and licence

Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D. Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

These are real, anonymised transactions from 2009–2011. Customer IDs are numbers only, and no personal details are included. The raw download isn't stored in this repository: `get_data.py` fetches it.
