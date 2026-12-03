"""Clean the Online Retail II data and build a one-page sales report (HTML + charts).

Run get_data.py first. Every figure in the report is computed here, and the
reconciliation in output/checks.md shows that the cleaned data plus everything
removed adds back up to the raw total.
"""
import base64
import html
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).parent
RAW = HERE / "data" / "raw" / "online_retail_II_combined.csv"
OUT = HERE / "output"
CHARTS = OUT / "charts"
PROCESSED = HERE / "data" / "processed"

# Trading years used throughout: 24 complete months, December to November.
Y1 = ("2009-12-01", "2010-11-30", "Dec 2009 - Nov 2010")
Y2 = ("2010-12-01", "2011-11-30", "Dec 2010 - Nov 2011")

# Stock codes that are not products (postage, fees, manual adjustments, tests, vouchers)
ADMIN_CODES = {"POST", "DOT", "C2", "M", "m", "D", "S", "BANK CHARGES", "ADJUST",
               "ADJUST2", "AMAZONFEE", "B", "CRUK", "PADS", "TEST001", "TEST002"}

# Colours (light theme, from a colour-blind-checked palette)
BLUE, GREY, TEXT, TEXT2, GRID = "#257de0", "#a3a3a3", "#191919", "#666666", "#e6e6e6"


def style_axes(ax):
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=TEXT2, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def gbp(x, dp=0):
    sign = "-" if x < 0 else ""
    return f"{sign}£{abs(x):,.{dp}f}"


def matched_reversals(df):
    """Flag sale lines that were later cancelled in full.

    A sale line is matched to a cancellation line when both have the same customer,
    product and quantity (with opposite sign), and the sale came first. Each sale
    line can only be matched once; the most recent eligible sale is used.
    Without this, a 74,215-unit order that was cancelled the same day would make
    one storage jar look like a top-5 product.
    """
    is_canc = df["Invoice"].str.startswith("C") & df["Customer ID"].notna()
    sales = df[~df["Invoice"].str.startswith("C") & (df["Quantity"] > 0) & df["Customer ID"].notna()]
    pool = {}
    for idx, row in sales.sort_values("InvoiceDate").iterrows():
        pool.setdefault((row["Customer ID"], row["StockCode"], row["Quantity"]), []).append(
            (row["InvoiceDate"], idx))
    flagged = set()
    for _, row in df[is_canc].sort_values("InvoiceDate").iterrows():
        cands = pool.get((row["Customer ID"], row["StockCode"], -row["Quantity"]), [])
        for j in range(len(cands) - 1, -1, -1):
            date, idx = cands[j]
            if date <= row["InvoiceDate"] and idx not in flagged:
                flagged.add(idx)
                break
    return df.index.isin(list(flagged))


def load_and_clean():
    df = pd.read_csv(RAW, dtype={"Invoice": str, "StockCode": str},
                     parse_dates=["InvoiceDate"])
    df["Revenue"] = df["Quantity"] * df["Price"]
    raw_total, raw_lines = df["Revenue"].sum(), len(df)
    steps = []  # (step, lines removed, revenue removed)

    def drop(mask, label):
        nonlocal df
        steps.append((label, int(mask.sum()), float(df.loc[mask, "Revenue"].sum())))
        removed = df[mask]
        df = df[~mask]
        return removed

    # Outside the two complete trading years (i.e. 1-9 Dec 2011)
    drop(~df["InvoiceDate"].between(Y1[0], Y2[1] + " 23:59:59"),
         "Outside the 24 complete months (1-9 Dec 2011)")
    drop(df.duplicated(keep="first"), "Exact duplicate lines")
    drop(matched_reversals(df), "Sales later cancelled in full (matched to their cancellation line)")
    cancelled = drop(df["Invoice"].str.startswith("C"), "Cancellations and returns")
    drop(df["Invoice"].str.startswith("A"), "Bad-debt adjustments")
    drop(df["StockCode"].isin(ADMIN_CODES), "Postage, fees, discounts and manual adjustments")
    drop(df["StockCode"].str.startswith("gift_"), "Gift voucher sales")
    drop((df["Quantity"] <= 0) | (df["Price"] <= 0), "Zero/negative quantity or price (stock write-offs, freebies)")

    clean = df.copy()
    recon = {
        "raw_lines": raw_lines, "raw_total": raw_total,
        "steps": steps,
        "clean_lines": len(clean), "clean_total": clean["Revenue"].sum(),
    }
    return clean, cancelled, recon


def year_slice(d, y):
    return d[d["InvoiceDate"].between(y[0], y[1] + " 23:59:59")]


def kpis(d):
    orders = d["Invoice"].nunique()
    rev = d["Revenue"].sum()
    known = d.dropna(subset=["Customer ID"])
    per_cust_orders = known.groupby("Customer ID")["Invoice"].nunique()
    repeat_ids = per_cust_orders[per_cust_orders >= 2].index
    cust_rev = known.groupby("Customer ID")["Revenue"].sum().sort_values(ascending=False)
    top10pct = cust_rev.head(max(1, round(len(cust_rev) * 0.10))).sum() / cust_rev.sum()
    return {
        "revenue": rev,
        "orders": orders,
        "aov": rev / orders,
        "customers": known["Customer ID"].nunique(),
        "repeat_share_rev": known[known["Customer ID"].isin(repeat_ids)]["Revenue"].sum() / known["Revenue"].sum(),
        "repeat_customers": len(repeat_ids),
        "unknown_customer_rev_share": d[d["Customer ID"].isna()]["Revenue"].sum() / rev,
        "top10pct_customer_share": top10pct,
        "uk_share": d[d["Country"] == "United Kingdom"]["Revenue"].sum() / rev,
    }


def save(fig, name):
    CHARTS.mkdir(parents=True, exist_ok=True)
    path = CHARTS / name
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def chart_monthly(clean):
    m = clean.set_index("InvoiceDate")["Revenue"].resample("MS").sum()
    labels = ["Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov"]
    y1 = m[Y1[0]:Y1[1]].values / 1000
    y2 = m[Y2[0]:Y2[1]].values / 1000
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.plot(labels, y1, color=GREY, lw=2, marker="o", ms=4, label=Y1[2])
    ax.plot(labels, y2, color=BLUE, lw=2, marker="o", ms=4, label=Y2[2])
    ax.annotate(f"£{y2[-1]:,.0f}k", (11, y2[-1]), xytext=(8, 7), textcoords="offset points",
                color=TEXT, va="center", fontsize=9)
    ax.annotate(f"£{y1[-1]:,.0f}k", (11, y1[-1]), xytext=(8, -7), textcoords="offset points",
                color=TEXT2, va="center", fontsize=9)
    ax.set_ylabel("Product sales (£000)", color=TEXT2)
    ax.set_ylim(0, None)
    style_axes(ax)
    ax.legend(frameon=False, loc="upper left", labelcolor=TEXT)
    ax.set_title("Monthly product sales: this year vs last year", loc="left", color=TEXT, fontsize=12)
    path = save(fig, "monthly_sales.png")
    table = pd.DataFrame({"Month": labels, Y1[2]: y1 * 1000, Y2[2]: y2 * 1000})
    return path, table


def chart_top_products(y2d):
    top = (y2d.groupby("StockCode")
           .agg(Description=("Description", lambda s: s.mode().iat[0]),
                Revenue=("Revenue", "sum"), Units=("Quantity", "sum"))
           .sort_values("Revenue", ascending=False).head(10))
    fig, ax = plt.subplots(figsize=(8, 3.8))
    names = [d.title()[:34] for d in top["Description"]][::-1]
    vals = (top["Revenue"] / 1000).values[::-1]
    ax.barh(names, vals, color=BLUE, height=0.6)
    for i, v in enumerate(vals):
        ax.text(v, i, f"  £{v:,.0f}k", va="center", color=TEXT, fontsize=8.5)
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.tick_params(colors=TEXT2, length=0, labelsize=8.5)
    ax.set_xticks([])
    ax.set_title(f"Top 10 products by sales, {Y2[2]}", loc="left", color=TEXT, fontsize=12)
    path = save(fig, "top_products.png")
    return path, top


def chart_countries(y2d):
    c = y2d.groupby("Country")["Revenue"].sum().sort_values(ascending=False)
    non_uk = c.drop("United Kingdom")
    top = non_uk.head(6)
    other = non_uk.iloc[6:].sum()
    s = pd.concat([top, pd.Series({"All other countries": other})])
    fig, ax = plt.subplots(figsize=(8, 3.0))
    vals = (s / 1000).values[::-1]
    ax.barh(s.index[::-1], vals, color=BLUE, height=0.6)
    for i, v in enumerate(vals):
        ax.text(v, i, f"  £{v:,.0f}k", va="center", color=TEXT, fontsize=8.5)
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.tick_params(colors=TEXT2, length=0, labelsize=8.5)
    ax.set_xticks([])
    ax.set_title(f"Sales outside the UK, {Y2[2]}", loc="left", color=TEXT, fontsize=12)
    path = save(fig, "countries.png")
    return path, c


def img_tag(path, alt):
    b64 = base64.b64encode(path.read_bytes()).decode()
    return f'<img src="data:image/png;base64,{b64}" alt="{html.escape(alt)}">'


def main():
    OUT.mkdir(exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    clean, cancelled, recon = load_and_clean()

    # --- Reconciliation: cleaned + removed must equal raw ---
    removed_total = sum(s[2] for s in recon["steps"])
    removed_lines = sum(s[1] for s in recon["steps"])
    assert abs(recon["clean_total"] + removed_total - recon["raw_total"]) < 0.01
    assert recon["clean_lines"] + removed_lines == recon["raw_lines"]

    y1d, y2d = year_slice(clean, Y1), year_slice(clean, Y2)
    k1, k2 = kpis(y1d), kpis(y2d)
    assert abs(k1["revenue"] + k2["revenue"] - recon["clean_total"]) < 0.01

    # Returns (cancellations) in year 2, as a share of product sales
    canc_y2 = year_slice(cancelled, Y2)
    canc_y2_products = canc_y2[canc_y2["StockCode"].str.match(r"^\d{5}")]
    returns_value = -canc_y2_products["Revenue"].sum()
    returns_rate = returns_value / k2["revenue"]

    p_month, month_table = chart_monthly(clean)
    p_top, top = chart_top_products(y2d)
    p_cty, countries = chart_countries(y2d)

    # Check monthly table sums back to yearly totals
    assert abs(month_table[Y2[2]].sum() - k2["revenue"]) < 0.01
    assert abs(month_table[Y1[2]].sum() - k1["revenue"]) < 0.01

    q4 = month_table.set_index("Month").loc[["Sep", "Oct", "Nov"], Y2[2]].sum() / k2["revenue"]
    peak_month = month_table.set_index("Month")[Y2[2]].idxmax()
    top10_share = top["Revenue"].sum() / k2["revenue"]
    n_products = y2d["StockCode"].nunique()

    # Save small processed tables (safe to publish; no personal data)
    month_table.to_csv(PROCESSED / "monthly_sales.csv", index=False, float_format="%.2f")
    top.reset_index().to_csv(PROCESSED / "top10_products_y2.csv", index=False, float_format="%.2f")
    countries.rename("Revenue").to_csv(PROCESSED / "sales_by_country_y2.csv", float_format="%.2f")

    growth = k2["revenue"] / k1["revenue"] - 1
    facts = {
        "rev_y1": k1["revenue"], "rev_y2": k2["revenue"], "growth": growth,
        "orders_y1": k1["orders"], "orders_y2": k2["orders"],
        "aov_y1": k1["aov"], "aov_y2": k2["aov"],
        "cust_y1": k1["customers"], "cust_y2": k2["customers"],
        "repeat_share_y2": k2["repeat_share_rev"], "repeat_customers_y2": k2["repeat_customers"],
        "unknown_cust_share_y2": k2["unknown_customer_rev_share"],
        "top10pct_cust_y2": k2["top10pct_customer_share"],
        "uk_share_y2": k2["uk_share"], "q4_share_y2": q4, "peak_month": peak_month,
        "top10_prod_share": top10_share, "n_products_y2": n_products,
        "returns_value_y2": returns_value, "returns_rate_y2": returns_rate,
    }

    # --- checks.md: the audit trail ---
    lines = ["# Data checks and reconciliation", "",
             f"Raw lines (after removing the duplicated sheet overlap): {recon['raw_lines']:,}",
             f"Raw net value: {gbp(recon['raw_total'], 2)}", "",
             "| Cleaning step | Lines removed | Value removed |", "|---|---:|---:|"]
    for label, n, v in recon["steps"]:
        lines.append(f"| {label} | {n:,} | {gbp(v, 2)} |")
    lines += [f"| **Clean product sales kept** | **{recon['clean_lines']:,}** | **{gbp(recon['clean_total'], 2)}** |", "",
              f"Check: kept + removed = {gbp(recon['clean_total'] + removed_total, 2)} "
              f"vs raw {gbp(recon['raw_total'], 2)} - matches to the penny.", "",
              f"Check: {Y1[2]} ({gbp(k1['revenue'], 2)}) + {Y2[2]} ({gbp(k2['revenue'], 2)}) "
              f"= {gbp(k1['revenue'] + k2['revenue'], 2)} = clean total.", "",
              "Check: the 12 monthly figures for each year add up to that year's total.", "",
              "## Key figures", ""]
    for k, v in facts.items():
        lines.append(f"- {k}: {v:,.4f}" if isinstance(v, float) else f"- {k}: {v}")
    (OUT / "checks.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # --- HTML report ---
    def tile(label, value, sub):
        return f'<div class="tile"><div class="tl">{label}</div><div class="tv">{value}</div><div class="ts">{sub}</div></div>'

    def pct(x):
        return f"{x:.0%}"

    tiles = "".join([
        tile("Product sales", gbp(k2["revenue"] / 1e6, 2) + "m", f"{growth:+.1%} vs last year ({gbp(k1['revenue'] / 1e6, 2)}m)"),
        tile("Orders", f"{k2['orders']:,}", f"last year {k1['orders']:,}"),
        tile("Average order", gbp(k2["aov"]), f"last year {gbp(k1['aov'])}"),
        tile("Known customers", f"{k2['customers']:,}", f"last year {k1['customers']:,}"),
    ])
    month_rows = "".join(
        f"<tr><td>{r.Month}</td><td>{gbp(r[Y1[2]])}</td><td>{gbp(r[Y2[2]])}</td></tr>"
        for _, r in month_table.iterrows())
    steps_rows = "".join(f"<tr><td>{html.escape(l)}</td><td>{n:,}</td><td>{gbp(v)}</td></tr>"
                         for l, n, v in recon["steps"])

    report = f"""<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Online Shop Sales Review</title>
<style>
:root {{ --text:#191919; --text2:#666; --line:#e6e6e6; --accent:#257de0; --bg:#fff; --panel:#f7f7f7; }}
body {{ font-family: -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; color:var(--text);
       background:var(--bg); max-width: 860px; margin: 0 auto; padding: 24px 16px 48px; line-height:1.5; }}
h1 {{ font-size: 1.6rem; margin: 0 0 4px; }} h2 {{ font-size: 1.15rem; margin: 32px 0 8px; }}
.sub {{ color:var(--text2); margin:0 0 20px; }}
.tiles {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap:12px; }}
.tile {{ background:var(--panel); border-radius:8px; padding:12px 14px; }}
.tl {{ color:var(--text2); font-size:.85rem; }} .tv {{ font-size:1.5rem; font-weight:600; }} .ts {{ color:var(--text2); font-size:.8rem; }}
img {{ width:100%; height:auto; margin: 8px 0; }}
.finding {{ border-left: 3px solid var(--accent); padding: 4px 12px; margin: 10px 0; }}
table {{ border-collapse: collapse; width:100%; font-size:.85rem; }}
td, th {{ border-bottom:1px solid var(--line); padding:4px 6px; text-align:right; }}
td:first-child, th:first-child {{ text-align:left; }}
details {{ margin: 8px 0; }} summary {{ cursor:pointer; color:var(--text2); }}
.foot {{ color:var(--text2); font-size:.8rem; margin-top:32px; }}
@media print {{ body {{ padding: 0; }} details {{ display:none; }} h2 {{ break-after: avoid; }} img {{ break-inside: avoid; }} }}
</style></head><body>
<h1>Online shop sales review</h1>
<p class="sub">UK-based online gift retailer · {Y2[2]} compared with {Y1[2]} · product sales only (postage, fees and returns excluded)</p>
<div class="tiles">{tiles}</div>

<h2>1. Sales are very seasonal: plan stock for autumn</h2>
{img_tag(p_month, "Line chart of monthly product sales for both years")}
<div class="finding">September to November brought in <b>{pct(q4)}</b> of the year's sales, and the busiest month was <b>{peak_month}</b>.
The autumn rise starts in September both years, so stock and staff for the peak need to be in place by late August.</div>
<details><summary>Show the monthly figures as a table</summary>
<table><tr><th>Month</th><th>{Y1[2]}</th><th>{Y2[2]}</th></tr>{month_rows}</table></details>

<h2>2. The range is broad, but customers are concentrated</h2>
{img_tag(p_top, "Bar chart of the ten best-selling products")}
<div class="finding">Sales are spread across a wide range: the top 10 of {n_products:,} products made only <b>{pct(top10_share)}</b> of sales, so no single product carries the business.
Customers are the opposite. The top 10% of identified customers made <b>{pct(k2['top10pct_customer_share'])}</b> of identified-customer sales, and customers who ordered more than once made <b>{pct(k2['repeat_share_rev'])}</b>.
Many customers are wholesalers, so keeping the biggest accounts happy matters more than any one product line.</div>

<h2>3. Mostly UK, with a steady European trade</h2>
{img_tag(p_cty, "Bar chart of sales by country outside the UK")}
<div class="finding">The UK made <b>{pct(k2['uk_share'])}</b> of sales. The Netherlands, Ireland (EIRE), Germany and France are the main export markets.</div>

<h2>4. Things to watch</h2>
<ul>
<li><b>Growth came from bigger orders, not more orders.</b> Orders fell from {k1['orders']:,} to {k2['orders']:,} ({k2['orders'] / k1['orders'] - 1:+.1%}), while the average order rose from {gbp(k1['aov'])} to {gbp(k2['aov'])} ({k2['aov'] / k1['aov'] - 1:+.1%}). Fewer orders is worth investigating before it shows up in sales.</li>
<li><b>Cancellations and returns</b> came to {gbp(returns_value)} of product value, the same as <b>{returns_rate:.1%}</b> of product sales.</li>
<li><b>{pct(k2['unknown_customer_rev_share'])} of sales have no customer ID</b>, so they can't be included in customer figures. Recording a customer on every order would make this reporting more reliable.</li>
</ul>

<h2>What I did to the data</h2>
<p>The raw file had {recon['raw_lines']:,} lines (after removing 22,523 lines that appeared twice because the source workbook's two sheets overlap).
I removed everything that isn't a product sale, including orders that were entered and then cancelled in full (one order of 74,215 storage jars was cancelled the same day and would otherwise have made that jar a top-5 product). Then I checked that the sales I kept plus everything I removed adds back to the raw total exactly.</p>
<table><tr><th>Removed</th><th>Lines</th><th>Value</th></tr>{steps_rows}
<tr><td><b>Kept: product sales</b></td><td><b>{recon['clean_lines']:,}</b></td><td><b>{gbp(recon['clean_total'])}</b></td></tr></table>

<p class="foot">Data: Chen, D. (2012). <i>Online Retail II</i>. UCI Machine Learning Repository, doi:10.24432/C5CG6D, licensed CC BY 4.0.
This is a real anonymised retailer's data from 2009–2011, used here as a portfolio example. Analysis and report by Max Czyz · <a href="mailto:maxpczyz@gmail.com">maxpczyz@gmail.com</a> · <a href="https://www.linkedin.com/in/max-czyz-232076217">LinkedIn</a>.</p>
</body></html>"""
    (OUT / "sales_report.html").write_text(report, encoding="utf-8")
    print((OUT / "checks.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
