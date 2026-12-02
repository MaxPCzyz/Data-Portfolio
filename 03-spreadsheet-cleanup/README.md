# Spreadsheet clean-up: from messy sales log to a workbook you can trust

**For:** an owner whose sales spreadsheet has grown messier over the years, and who no longer quite believes the totals.

![Before and after summary](output/summary_preview.png)

## The problem

Pear Tree Lane Cider & Preserves is a **fictional** Herefordshire producer, with simulated data. It keeps its 2025 sales in a typical home-grown spreadsheet:

- four quarterly tabs, each laid out slightly differently
- dates typed in four different formats
- the same product spelt 29 different ways
- prices typed as text
- hand-typed totals with typing slips
- rows pasted in twice
- monthly subtotals mixed in among the orders

Nobody can say for sure what the year's sales were.

## What I did

1. **Combined the four tabs** into one Orders table with one set of headings.
2. **Fixed every issue the data showed**, with each fix recorded in a cleaning log:
   - converted text dates and prices to real values
   - matched product and channel names to one standard list
   - removed rows pasted in twice and subtotal rows
   - recalculated line totals as quantity × price
3. **Didn't guess silently.** For 89 rows (blank quantities worked out from the total, and typed totals that didn't match), the workbook keeps the old value and highlights the row so the owner can confirm it.
4. **Built a formula-driven workbook** ([clean_sales_2025.xlsx](output/clean_sales_2025.xlsx)):
   - **Orders:** an Excel Table, with line totals and categories as formulas
   - **Summary:** monthly sales by channel and sales by product, using SUMIFS, so it updates when new orders are added
   - **Checks:** shows OK when everything adds up
   - **Cleaning log**
5. **Proved it worked.** The data was generated with a hidden answer key that the clean-up script never sees:
   - all 1,546 cleaned rows match the answer key exactly, and the total (£27,780.26) matches to the penny
   - the owner's 12 old monthly subtotals all reconcile with the clean data
   - every formula was recalculated independently in LibreOffice and agreed with the Python figures

One-page summary: [PDF](output/one_page_summary.pdf) · [HTML](output/one_page_summary.html)

## The result

- **2025 sales:** £27,780.26 across 1,546 order lines
  - online shop 39%
  - farmers' markets 32%
  - wholesale 29%
- **November is the busiest month.** November and December together make 29% of the year.

## The decisions it supports

- **A trustworthy year-end figure** for the accountant.
- **Which channels are worth the effort**, especially market days against wholesale.
- **A workbook that stays clean:** new orders go into one table, and everything else updates itself.

## Run it yourself

```bash
pip install -r ../requirements.txt
python make_messy.py     # creates data/messy_sales_log_2025.xlsx and the hidden answer key
python clean.py          # reads ONLY the messy workbook; writes output/clean_sales_2025.xlsx + log
python verify.py         # compares with the answer key; recalculates formulas if LibreOffice is installed
python make_summary.py   # one-page before/after summary (HTML)
PDF_SCALE=0.85 python ../html_to_pdf.py output/one_page_summary.html   # optional one-page PDF
```

## Data

Simulated with a fixed random seed, so everything can be reproduced exactly. The business and all wholesale customers are made up and marked "(example)". Online orders carry order numbers only, so there's no personal data anywhere.
