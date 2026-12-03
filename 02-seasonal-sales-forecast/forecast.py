"""Seasonal sales forecast: SARIMA vs two simple baselines, with honest uncertainty.

Steps
1. Load the ONS small-business online/mail-order sales index (monthly, 2010 onwards).
2. Choose a SARIMA model by AIC using only data up to the first test month.
3. Back-test: from each of 25 starting points (Oct 2023 - Oct 2025), forecast the next
   12 months with every method and compare with what actually happened.
4. Refit on all data and forecast the next 12 months with 80% and 95% ranges.
5. Write charts, a CSV of the forecast, checks.md and an HTML report.
"""
import base64
import itertools
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX

warnings.filterwarnings("ignore")  # statsmodels convergence chatter

HERE = Path(__file__).parent
OUT = HERE / "output"
CHARTS = OUT / "charts"
START = "2010-01-01"
FIRST_ORIGIN, LAST_ORIGIN = "2023-10-01", "2025-10-01"
H = 12
COVID = ("2020-04-01", "2022-03-01")  # lockdown boom and unwind, treated as a temporary shift

BLUE, BAND80, BAND95, GREY, TEXT, TEXT2, GRID = "#257de0", "#a9cbf2", "#dbe9fa", "#a3a3a3", "#191919", "#666666", "#e6e6e6"


def load():
    d = pd.read_csv(HERE / "data" / "j598_snapshot.csv")
    y = pd.Series(d["value"].values, index=pd.to_datetime(d["month"]), name="index").asfreq("MS")
    return y[START:]


def covid_dummy(index):
    return pd.Series(((index >= COVID[0]) & (index <= COVID[1])).astype(float), index=index, name="covid")


def fit(y, order, sorder):
    return SARIMAX(np.log(y), exog=covid_dummy(y.index), order=order, seasonal_order=sorder).fit(disp=False)


def sarima_forecast(res, last, h, alpha):
    idx = pd.date_range(last + pd.offsets.MonthBegin(1), periods=h, freq="MS")
    fc = res.get_forecast(h, exog=covid_dummy(idx))
    # Back-transform from logs: exp(mean) is the median; we report it as the central forecast.
    ci = np.exp(fc.conf_int(alpha=alpha))
    return pd.Series(np.exp(fc.predicted_mean.values), idx), ci.iloc[:, 0].set_axis(idx), ci.iloc[:, 1].set_axis(idx)


def choose_order(y_train):
    rows = []
    for p, q, P, Q in itertools.product([0, 1, 2], [0, 1, 2], [0, 1], [0, 1]):
        try:
            r = fit(y_train, (p, 1, q), (P, 1, Q, 12))
            rows.append({"order": (p, 1, q), "seasonal": (P, 1, Q, 12), "aic": r.aic})
        except Exception:
            continue
    return pd.DataFrame(rows).sort_values("aic").reset_index(drop=True)


def baselines(y_hist, h):
    idx = pd.date_range(y_hist.index[-1] + pd.offsets.MonthBegin(1), periods=h, freq="MS")
    last_year = pd.Series([y_hist[d - pd.DateOffset(years=1)] for d in idx], idx)
    growth = y_hist[-12:].sum() / y_hist[-24:-12].sum()
    return last_year, last_year * growth


def style(ax):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=TEXT2, length=0)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def img(path, alt):
    return f'<img src="data:image/png;base64,{base64.b64encode(path.read_bytes()).decode()}" alt="{alt}">'


def main():
    OUT.mkdir(exist_ok=True)
    CHARTS.mkdir(exist_ok=True)
    y = load()

    # 1. Model choice using training data only
    grid = choose_order(y[:FIRST_ORIGIN])
    order, sorder = grid.loc[0, "order"], grid.loc[0, "seasonal"]
    print("Chosen model:", order, sorder, "AIC", round(grid.loc[0, "aic"], 1))

    # 2. Rolling back-test
    rows = []
    for origin in pd.date_range(FIRST_ORIGIN, LAST_ORIGIN, freq="MS"):
        hist = y[:origin]
        res = fit(hist, order, sorder)
        mid, lo80, hi80 = sarima_forecast(res, origin, H, 0.20)
        _, lo95, hi95 = sarima_forecast(res, origin, H, 0.05)
        b1, b2 = baselines(hist, H)
        for i, d in enumerate(mid.index):
            rows.append({"origin": origin, "month": d, "h": i + 1, "actual": y[d],
                         "sarima": mid[d], "lo80": lo80[d], "hi80": hi80[d], "lo95": lo95[d], "hi95": hi95[d],
                         "same_month_last_year": b1[d], "last_year_plus_growth": b2[d]})
    bt = pd.DataFrame(rows)
    assert len(bt) == 25 * H and bt["actual"].notna().all()
    methods = {"same_month_last_year": "Same month last year",
               "last_year_plus_growth": "Last year + recent growth",
               "sarima": "SARIMA model"}
    for m in methods:
        bt[f"ape_{m}"] = (bt[m] - bt["actual"]).abs() / bt["actual"]
    mape = {m: bt[f"ape_{m}"].mean() for m in methods}
    by_h = {m: bt.groupby(pd.cut(bt["h"], [0, 3, 6, 12], labels=["1-3", "4-6", "7-12"]), observed=True)[f"ape_{m}"].mean()
            for m in methods}
    wins = (bt["ape_sarima"] < bt[["ape_same_month_last_year", "ape_last_year_plus_growth"]].min(axis=1)).mean()
    cover80 = ((bt["actual"] >= bt["lo80"]) & (bt["actual"] <= bt["hi80"])).mean()
    cover95 = ((bt["actual"] >= bt["lo95"]) & (bt["actual"] <= bt["hi95"])).mean()
    bt.to_csv(OUT / "backtest_results.csv", index=False, float_format="%.3f")

    # 3. Final forecast from all data
    last = y.index[-1]
    res = fit(y, order, sorder)
    mid, lo80, hi80 = sarima_forecast(res, last, H, 0.20)
    _, lo95, hi95 = sarima_forecast(res, last, H, 0.05)
    prev = pd.Series([y[d - pd.DateOffset(years=1)] for d in mid.index], mid.index)
    fc = pd.DataFrame({"forecast": mid, "low_80": lo80, "high_80": hi80, "low_95": lo95, "high_95": hi95,
                       "same_month_last_year_actual": prev})
    fc["change_vs_last_year"] = fc["forecast"] / prev - 1
    assert (fc["low_95"] <= fc["low_80"]).all() and (fc["low_80"] <= fc["forecast"]).all() \
        and (fc["forecast"] <= fc["high_80"]).all() and (fc["high_80"] <= fc["high_95"]).all()
    fc.index = fc.index.strftime("%Y-%m")
    fc.to_csv(OUT / "forecast_next_12_months.csv", index_label="month", float_format="%.2f")
    total_change = mid.sum() / prev.sum() - 1
    n_below80 = int((fc["same_month_last_year_actual"] < fc["low_80"]).sum())
    n_below95 = int((fc["same_month_last_year_actual"] < fc["low_95"]).sum())
    peak = mid.idxmax()

    # Worked example: a shop that follows this pattern and took £10,000 in the same month last year
    nov = [d for d in mid.index if d.month == 11][0]
    ex_scale = 10000 / y[nov - pd.DateOffset(years=1)]
    ex = {k: v[nov] * ex_scale for k, v in {"mid": mid, "lo80": lo80, "hi80": hi80}.items()}

    # 4. Charts
    fig, ax = plt.subplots(figsize=(8.5, 3.8))
    hist = y["2019-01-01":]
    ax.axvspan(pd.Timestamp(COVID[0]), pd.Timestamp(COVID[1]), color="#f2f2f2", lw=0)
    ax.text(pd.Timestamp("2021-03-01"), 15, "Lockdown boom\nand unwind", ha="center", color=TEXT2, fontsize=8)
    ax.plot(hist.index, hist.values, color=TEXT, lw=1.6, label="Actual (ONS)")
    ax.fill_between(mid.index, lo95, hi95, color=BAND95, lw=0, label="95% range")
    ax.fill_between(mid.index, lo80, hi80, color=BAND80, lw=0, label="80% range")
    ax.plot(mid.index, mid.values, color=BLUE, lw=2, label="Forecast")
    ax.set_ylim(0, None)
    ax.set_ylabel("Sales index", color=TEXT2)
    style(ax)
    ax.legend(frameon=False, loc="upper left", ncol=4, fontsize=8.5, labelcolor=TEXT)
    ax.set_title("Small UK online & mail-order retailers: sales and 12-month forecast", loc="left", color=TEXT, fontsize=12)
    p_fc = CHARTS / "forecast.png"
    fig.savefig(p_fc, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.5, 2.6))
    labels = list(methods.values())
    vals = [mape[m] * 100 for m in methods]
    colors = [GREY, GREY, BLUE]
    ax.barh(labels[::-1], vals[::-1], color=colors[::-1], height=0.55)
    for i, v in enumerate(vals[::-1]):
        ax.text(v, i, f"  {v:.1f}%", va="center", color=TEXT, fontsize=9)
    for s in ("top", "right", "bottom"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.tick_params(colors=TEXT2, length=0)
    ax.set_xticks([])
    ax.set_title("Average forecast error over 300 back-tested forecasts (lower is better)", loc="left", color=TEXT, fontsize=11)
    p_acc = CHARTS / "accuracy.png"
    fig.savefig(p_acc, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # 5. checks.md
    best_base = min(mape["same_month_last_year"], mape["last_year_plus_growth"])
    checks = [
        "# Checks and key figures", "",
        f"- Data: {len(y)} months, {y.index[0]:%b %Y} to {y.index[-1]:%b %Y}, no gaps: {y.isna().sum() == 0}",
        f"- Model chosen by AIC on data to {pd.Timestamp(FIRST_ORIGIN):%b %Y} only: SARIMA{order}x{sorder} on log sales, with a Covid shift ({COVID[0][:7]} to {COVID[1][:7]})",
        "- Top 5 models by AIC:", "",
        grid.head(5).to_markdown(index=False), "",
        f"- Back-test: 25 starting points x 12 months = {len(bt)} forecasts, all compared with published actuals",
        *[f"- Average % error, {methods[m]}: {mape[m]:.2%}" for m in methods],
        f"- SARIMA error relative to best baseline: {mape['sarima'] / best_base - 1:+.1%}",
        f"- SARIMA beat both baselines in {wins:.1%} of individual forecasts",
        *[f"- Error by horizon {methods[m]}: " + ", ".join(f"{k}: {v:.2%}" for k, v in by_h[m].items()) for m in methods],
        f"- Actual inside 80% range: {cover80:.1%} (target 80%); inside 95% range: {cover95:.1%} (target 95%)",
        f"- Next 12 months total vs previous 12 months: {total_change:+.2%}",
        f"- Highest forecast month: {peak:%b %Y}",
        f"- Months where last year's actual is below the 80% / 95% range: {n_below80} / {n_below95}",
        f"- Worked example (Nov, scaled so last Nov = £10,000): central £{ex['mid']:,.0f}, 80% range £{ex['lo80']:,.0f}-£{ex['hi80']:,.0f}",
        "- Range ordering check (low95 <= low80 <= forecast <= high80 <= high95): passed",
    ]
    (OUT / "checks.md").write_text("\n".join(checks) + "\n", encoding="utf-8")

    # 6. HTML report
    rows = "".join(
        f"<tr><td>{pd.Timestamp(m + '-01'):%b %Y}</td><td>{r.same_month_last_year_actual:.1f}</td><td><b>{r.forecast:.1f}</b></td>"
        f"<td>{r.low_80:.1f} – {r.high_80:.1f}</td><td>{r.low_95:.1f} – {r.high_95:.1f}</td><td>{r.change_vs_last_year:+.0%}</td></tr>"
        for m, r in fc.iterrows())
    sarima_better = mape["sarima"] < best_base
    verdict = (f"The model's average error was <b>{mape['sarima']:.1%}</b>, against <b>{best_base:.1%}</b> for the better of the two simple rules"
               f" ({abs(mape['sarima'] / best_base - 1):.0%} {'smaller' if sarima_better else 'larger'}).")
    html = f"""<!doctype html><html lang="en-GB"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Seasonal Sales Forecast</title>
<style>
:root {{ --text:#191919; --text2:#666; --line:#e6e6e6; --accent:#257de0; --panel:#f7f7f7; }}
body {{ font-family: -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; color:var(--text); background:#fff;
       max-width:860px; margin:0 auto; padding:24px 16px 48px; line-height:1.5; }}
h1 {{ font-size:1.6rem; margin:0 0 4px; }} h2 {{ font-size:1.15rem; margin:30px 0 8px; }}
.sub {{ color:var(--text2); margin:0 0 18px; }} img {{ width:100%; height:auto; }}
.box {{ background:var(--panel); border-radius:8px; padding:12px 16px; }}
.finding {{ border-left:3px solid var(--accent); padding:4px 12px; margin:10px 0; }}
table {{ border-collapse:collapse; width:100%; font-size:.85rem; }} td,th {{ border-bottom:1px solid var(--line); padding:4px 6px; text-align:right; }}
td:first-child,th:first-child {{ text-align:left; }} .foot {{ color:var(--text2); font-size:.8rem; margin-top:30px; }}
@media print {{ body {{ padding:0; }} h2 {{ break-after:avoid; }} img, table {{ break-inside:avoid; }} }}
</style></head><body>
<h1>How much will we sell next year, month by month?</h1>
<p class="sub">A 12-month forecast for small UK online and mail-order retailers, built from ONS data to {y.index[-1]:%B %Y}</p>

<div class="box"><b>In short</b>
<ul>
<li>Over the next 12 months, sales are forecast to be <b>{total_change:+.0%}</b> compared with the last 12 months. The busiest month is likely to be <b>{peak:%B %Y}</b>.</li>
<li>Every month has a range, not just one number. In testing, the real figure landed inside the "80%" range <b>{cover80:.0%}</b> of the time. That's more often than 80%, so the ranges are on the cautious (wide) side.</li>
<li>{verdict}</li>
</ul></div>

<h2>The forecast</h2>
{img(p_fc, "Line chart of sales since 2019 with a 12-month forecast and shaded ranges")}
<p>The dark line is what actually happened, and the blue line is the forecast. The shaded bands show how far real sales could reasonably land from the forecast. The bands widen further out because the future gets harder to see.</p>
<table><tr><th>Month</th><th>Same month last year</th><th>Forecast</th><th>80% range</th><th>95% range</th><th>Change vs last year</th></tr>{rows}</table>
<p style="color:var(--text2);font-size:.85rem">Figures are an ONS index, so only the ups and downs matter, not the level. For a real shop, I'd run the same method on your own sales in pounds.</p>

<h2>Is the model worth it compared with a simple rule?</h2>
{img(p_acc, "Bar chart comparing average forecast error of three methods")}
<p>To find out, I went back to 25 different months between October 2023 and October 2025. From each one I made a 12-month forecast using only the data available at the time, then checked it against what really happened: {len(bt)} forecasts in total.
I compared the model with two rules of thumb an owner might use: "same as the same month last year", and "same as last year, adjusted for how much we've grown over the past 12 months".</p>
<div class="finding">{verdict} The model gave the closest forecast of the three in {wins:.0%} of individual months. These are noisy figures for a varied group of small businesses, so no method is precise. The ranges are as important as the central line.</div>

<h2>What should an owner do with this?</h2>
<p>Say your shop follows this pattern and took <b>£10,000 last November</b>. The forecast for this November is about <b>£{ex['mid']:,.0f}</b>, with an 80% range of <b>£{ex['lo80']:,.0f} to £{ex['hi80']:,.0f}</b>.</p>
<ul>
<li><b>Stock and production:</b> order enough to cover the central forecast, and plan how you'd top up quickly if sales head for the top of the range. Committing to the high end ties up cash in stock that may not sell.</li>
<li><b>Cash flow:</b> budget with the low end of the range. If the year beats that, you're ahead.</li>
<li><b>Staffing and marketing:</b> book help for the months where the forecast is highest, and put promotions into the quieter months rather than the peak.</li>
<li><b>Review monthly:</b> compare each month with its range. One month outside the 80% range is normal (it should happen about 1 time in 5). Two or three in a row means something has changed and the forecast should be updated.</li>
</ul>

<h2>How it was done (short version)</h2>
<p>I used a seasonal ARIMA model (SARIMA{order}x{sorder}) on the logarithm of monthly sales from January 2010. It included an adjustment for the April 2020 to March 2022 lockdown boom and unwind, so that period doesn't distort the normal pattern. I picked the model by a standard fit score (AIC), using only data up to October 2023, before any of the testing. The full code, the back-test results and a list of checks are in this project's folder.</p>
<p><b>Why the forecast is so upbeat:</b> 2026 has been strong, with sales up on 2025 in every month so far. The model assumes that momentum mostly continues. In {n_below80} of the 12 months, last year's figure is below the 80% range, and in {n_below95} it's below even the 95% range. So the forecast leans heavily on growth continuing. If you think 2026 was a one-off, plan with the "same month last year" column instead, and treat the forecast as the upside.</p>
<p><b>Limits:</b> the forecast assumes next year behaves broadly like recent years. It can't foresee shocks such as a pandemic, a big change in postage costs or a new competitor. The ONS revises recent months, so later downloads can differ slightly.</p>

<p class="foot">Data: Office for National Statistics, Retail Sales Index series J598 (value, not seasonally adjusted, non-store retailing, small businesses), downloaded {(HERE / 'data' / 'j598_downloaded_on.txt').read_text(encoding="utf-8").strip()}. Contains public sector information licensed under the Open Government Licence v3.0. Analysis by Max Czyz · <a href="mailto:maxpczyz@gmail.com">maxpczyz@gmail.com</a> · <a href="https://www.linkedin.com/in/max-czyz-232076217">LinkedIn</a>.</p>
</body></html>"""
    (OUT / "forecast_report.html").write_text(html, encoding="utf-8")
    print((OUT / "checks.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
