# Checks and key figures

- Data: 202 months, Jan 2010 to Oct 2026, no gaps: True
- Model chosen by AIC on data to Oct 2023 only: SARIMA(1, 1, 1)x(1, 1, 1, 12) on log sales, with a Covid shift (2020-04 to 2022-03)
- Top 5 models by AIC:

| order     | seasonal      |      aic |
|:----------|:--------------|---------:|
| (1, 1, 1) | (1, 1, 1, 12) | -321.696 |
| (1, 1, 2) | (1, 1, 1, 12) | -320.707 |
| (0, 1, 2) | (1, 1, 1, 12) | -319.911 |
| (2, 1, 1) | (1, 1, 1, 12) | -319.892 |
| (0, 1, 1) | (1, 1, 1, 12) | -319.813 |

- Back-test: 25 starting points x 12 months = 300 forecasts, all compared with published actuals
- Average % error, Same month last year: 7.91%
- Average % error, Last year + recent growth: 11.60%
- Average % error, SARIMA model: 6.96%
- SARIMA error relative to best baseline: -12.0%
- SARIMA beat both baselines in 46.3% of individual forecasts
- Error by horizon Same month last year: 1-3: 8.42%, 4-6: 7.70%, 7-12: 7.77%
- Error by horizon Last year + recent growth: 1-3: 10.13%, 4-6: 11.76%, 7-12: 12.25%
- Error by horizon SARIMA model: 1-3: 5.82%, 4-6: 6.30%, 7-12: 7.87%
- Actual inside 80% range: 94.3% (target 80%); inside 95% range: 100.0% (target 95%)
- Next 12 months total vs previous 12 months: +14.53%
- Highest forecast month: Nov 2026
- Months where last year's actual is below the 80% / 95% range: 5 / 2
- Worked example (Nov, scaled so last Nov = £10,000): central £12,742, 80% range £11,611-£13,983
- Range ordering check (low95 <= low80 <= forecast <= high80 <= high95): passed
