# Max Czyz: sales reporting and forecasting for small businesses

I'm a maths graduate (BSc Mathematics, University of York) based in Herefordshire. I help small independent businesses, especially food, drink and craft producers that sell online, make sense of the sales data they already have:

- **clear reports:** what's selling, to whom, and when
- **honest forecasts:** how much to make, order or budget for the busy season
- **spreadsheets you can trust**

These three projects show how I work. Each one starts with a business question, uses free public or simulated data, and ends with a decision the owner can make. Every number has been checked by running the code and reconciling the totals.

Reports are also available in Polish (*raporty dostępne również po polsku*).

---

## 1. [Online shop sales review](01-online-shop-sales-dashboard/)

<img src="01-online-shop-sales-dashboard/output/charts/monthly_sales.png" width="600" alt="Monthly sales chart">

About a million order lines from a real UK online gift retailer, cleaned and turned into a one-page sales review. I caught a duplicated week in the source data, and a 74,215-unit order that was cancelled the same day and would have distorted the results.

**Supports:** stocking for the autumn peak, which customers to look after, and why order numbers are falling.
[Report (PDF)](01-online-shop-sales-dashboard/output/sales_report.pdf) · [How it was done](01-online-shop-sales-dashboard/)

## 2. [Seasonal sales forecast](02-seasonal-sales-forecast/)

<img src="02-seasonal-sales-forecast/output/charts/forecast.png" width="600" alt="Forecast chart with ranges">

A 12-month forecast with ranges for small UK online retailers (ONS data). I tested it on 300 past forecasts against "same as last year". The model's average error was 12% smaller, and the report is clear about where it's uncertain.

**Supports:** how much stock to order, how much cash to keep back, and when to book extra help.
[Report (PDF)](02-seasonal-sales-forecast/output/forecast_report.pdf) · [How it was done](02-seasonal-sales-forecast/)

## 3. [Spreadsheet clean-up](03-spreadsheet-cleanup/)

<img src="03-spreadsheet-cleanup/output/summary_preview.png" width="600" alt="Before and after spreadsheet">

A messy four-tab sales log (fictional Herefordshire cider and preserves maker) rebuilt as one formula-driven workbook with automatic checks. All 1,546 rows were verified against a hidden answer key, matching to the penny.

**Supports:** a year-end figure you can trust, and a spreadsheet that stays clean.
[Summary (PDF)](03-spreadsheet-cleanup/output/one_page_summary.pdf) · [Clean workbook (.xlsx)](03-spreadsheet-cleanup/output/clean_sales_2025.xlsx) · [How it was done](03-spreadsheet-cleanup/)

---

## Tools

Python (pandas, statsmodels, matplotlib), SQL, Excel (SUMIFS, tables, data checks), and time series forecasting (ARIMA, state-space and spectral methods).

## How I handle client data

Your data is used only for your project, and it's stored securely. It's never put into AI tools unless it's been anonymised first, and it's deleted when the work is finished unless you ask me to keep it.

## Work with me

[maxpczyz@gmail.com](mailto:maxpczyz@gmail.com) · [LinkedIn](https://www.linkedin.com/in/max-czyz-232076217) · Herefordshire, UK · in person locally or remotely anywhere in the UK

---

<details><summary>Running the code</summary>

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Then follow the "Run it yourself" steps in each project's README. To make PDFs from the HTML reports you'll also need `pip install playwright` and `playwright install chromium`, then run `python html_to_pdf.py <report.html>`.

**Data sources:**
- UCI *Online Retail II* (CC BY 4.0)
- ONS Retail Sales Index (Open Government Licence v3.0)
- simulated data (project 3)

</details>
