# Data checks and reconciliation

Raw lines (after removing the duplicated sheet overlap): 1,044,848
Raw net value: £18,909,762.12

| Cleaning step | Lines removed | Value removed |
|---|---:|---:|
| Outside the 24 complete months (1-9 Dec 2011) | 25,526 | £433,686.01 |
| Exact duplicate lines | 11,533 | £53,261.47 |
| Sales later cancelled in full (matched to their cancellation line) | 6,288 | £537,843.42 |
| Cancellations and returns | 18,745 | -£1,256,961.34 |
| Bad-debt adjustments | 6 | -£147,614.08 |
| Postage, fees, discounts and manual adjustments | 4,269 | £695,529.39 |
| Gift voucher sales | 98 | £1,747.84 |
| Zero/negative quantity or price (stock write-offs, freebies) | 5,910 | £0.00 |
| **Clean product sales kept** | **972,473** | **£18,592,269.41** |

Check: kept + removed = £18,909,762.12 vs raw £18,909,762.12 - matches to the penny.

Check: Dec 2009 - Nov 2010 (£9,214,350.96) + Dec 2010 - Nov 2011 (£9,377,918.45) = £18,592,269.41 = clean total.

Check: the 12 monthly figures for each year add up to that year's total.

## Key figures

- rev_y1: 9,214,350.9600
- rev_y2: 9,377,918.4500
- growth: 0.0178
- orders_y1: 19599
- orders_y2: 18836
- aov_y1: 470.1439
- aov_y2: 497.8721
- cust_y1: 4226
- cust_y2: 4284
- repeat_share_y2: 0.9300
- repeat_customers_y2: 2736
- unknown_cust_share_y2: 0.1501
- top10pct_cust_y2: 0.5985
- uk_share_y2: 0.8444
- q4_share_y2: 0.3763
- peak_month: Nov
- top10_prod_share: 0.0808
- n_products_y2: 3900
- returns_value_y2: 301,809.8000
- returns_rate_y2: 0.0322
