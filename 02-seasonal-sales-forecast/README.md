# Seasonal sales forecast: how much will we sell next year, month by month?

**For:** an owner deciding how much stock to order or make, how much cash to keep back, and when to book extra help.

![Forecast chart](output/charts/forecast.png)

## The problem

Small online sellers have very seasonal sales. Order too little before the busy months and you miss sales. Order too much and cash is stuck in stock. Most owners plan with "about the same as last year". Is a proper forecast any better, and how sure can you be?

## What I did

- **Used official ONS data** for small UK online and mail-order retailers: monthly from January 2010 to October 2026. It stands in for a real shop's own sales history.
- **Built a seasonal forecasting model (SARIMA).** It includes an adjustment for the 2020–22 lockdown boom and unwind, so that period doesn't distort the normal pattern. I chose the model using only data up to October 2023, before any testing.
- **Tested it honestly.** I went back to 25 different months (Oct 2023 – Oct 2025). From each one I forecast the next 12 months using only the data available at the time, then compared the forecast with what actually happened: 300 forecasts in all. The model was up against two rules of thumb:
  - "same month last year"
  - "last year + recent growth"
- **Forecast the next 12 months** with an 80% and a 95% range for every month, then turned it into practical advice.

## The result

| Method | Average error (300 back-tested forecasts) |
|---|---:|
| Same month last year | 7.9% |
| Last year + recent growth | 11.6% |
| **SARIMA model** | **7.0%** |

- The model's average error was **12% smaller** than the best simple rule, but it wasn't better every time: it gave the closest forecast in 46% of individual months. That's an honest, modest gain on noisy data.
- **The ranges are cautious.** The real figure fell inside the "80%" range 94% of the time, and inside the 95% range every time.
- **Next 12 months:** forecast +15% on the previous 12 months, with November the peak. This leans heavily on 2026's strong growth continuing. In 5 of the 12 months, last year's figure is below the 80% range, and the report says so plainly.

Full report: [HTML](output/forecast_report.html) · [PDF](output/forecast_report.pdf) · forecast table [CSV](output/forecast_next_12_months.csv) · every back-test forecast [CSV](output/backtest_results.csv) · [checks.md](output/checks.md)

## The decisions it supports

Worked example: a shop that took £10,000 last November should plan for about £12,700 this November, with an 80% range of £11,600–£14,000.

- **Stock:** cover the central forecast, and have a top-up plan for the high end.
- **Cash:** budget using the low end of the range.
- **Staff and promotions:** book help for the peak months, and run promotions in the quiet ones.
- **Monthly check:** if two or three months in a row land outside the range, update the forecast.

## Run it yourself

```bash
pip install -r ../requirements.txt
python get_data.py --refresh   # optional: re-download from ONS (recent months may be revised)
python forecast.py             # ~30 seconds: model choice, back-test, forecast, charts, report
python ../html_to_pdf.py output/forecast_report.html   # optional PDF
```

The results above come from the snapshot in `data/j598_snapshot.csv` (downloaded 1 December 2026).

## Data and licence

Office for National Statistics, Retail Sales Index, series J598: value, not seasonally adjusted, non-store retailing, small businesses. Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).

The figures are an index, so only the ups and downs matter, not the level. For a client, I'd run the same method on their own sales in pounds.
