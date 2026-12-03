"""Build the one-page before/after summary (output/one_page_summary.html) from the real files."""
import html
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

HERE = Path(__file__).parent
OUT = HERE / "output"


def esc(v):
    if v is None:
        return ''
    if hasattr(v, "strftime"):
        return v.strftime("%d/%m/%Y") + ' <span class="tag">date</span>'
    return html.escape(str(v)).replace(" ", "&nbsp;") if str(v).startswith(" ") or str(v).endswith(" ") else html.escape(str(v))


def main():
    clean = pd.read_csv(OUT / "clean_orders.csv")
    log = pd.read_csv(OUT / "cleaning_log.csv")
    total = clean["line_total"].sum()
    by_ch = clean.groupby("channel")["line_total"].sum().sort_values(ascending=False)
    clean["month"] = pd.to_datetime(clean["date"]).dt.to_period("M")
    by_m = clean.groupby("month")["line_total"].sum()
    peak = by_m.idxmax()
    nd = by_m[[pd.Period("2025-11"), pd.Period("2025-12")]].sum() / total
    flagged = (clean["flag"].fillna("") != "").sum()
    raw_rows = sum(len(list(ws.iter_rows())) for ws in load_workbook(HERE / "data" / "messy_sales_log_2025.xlsx").worksheets)

    # Before: a slice of the Jul-Sep tab exactly as it is; After: the same orders in the clean table
    wb = load_workbook(HERE / "data" / "messy_sales_log_2025.xlsx")
    ws = wb["Jul-Sep"]
    before = [r for r in ws.iter_rows(min_row=3, max_row=11, values_only=True)]
    srcs = [f"Jul-Sep!{i}" for i in range(4, 12)]
    after = clean[clean["source"].isin(srcs)]

    btable = "".join("<tr>" + "".join(f"<{'th' if i == 0 else 'td'}>{esc(v)}</{'th' if i == 0 else 'td'}>" for v in r) + "</tr>"
                     for i, r in enumerate(before))
    atable = "<tr><th>Order ID</th><th>Date</th><th>Channel</th><th>Product</th><th>Qty</th><th>Price</th><th>Line total</th></tr>" + "".join(
        f"<tr><td>{r.order_id}</td><td>{pd.Timestamp(r.date):%d/%m/%Y}</td><td>{html.escape(r.channel)}</td><td>{html.escape(r.product)}</td>"
        f"<td>{r.qty}</td><td>£{r.unit_price:.2f}</td><td>£{r.line_total:.2f}</td></tr>" for r in after.itertuples())
    issues = "".join(f"<tr><td>{html.escape(r.Issue)}</td><td>{r._2:,}</td></tr>" for r in log.itertuples() if r._2 > 0 and "couldn't" not in r.Issue)

    page = f"""<!doctype html><html lang="en-GB"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Spreadsheet Clean-up Summary</title>
<style>
:root {{ --text:#191919; --text2:#666; --line:#e6e6e6; --accent:#257de0; --panel:#f7f7f7; --warn:#fff2cc; }}
body {{ font-family:-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif; color:var(--text); background:#fff; max-width:900px;
       margin:0 auto; padding:20px 16px; font-size:13px; line-height:1.4; }}
h1 {{ font-size:1.4rem; margin:0 0 2px; }} h2 {{ font-size:1rem; margin:14px 0 6px; }} .sub {{ color:var(--text2); margin:0 0 10px; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:8px; }}
.tile {{ background:var(--panel); border-radius:6px; padding:8px 10px; }} .tv {{ font-size:1.25rem; font-weight:600; }} .tl {{ color:var(--text2); font-size:.8rem; }}
.wrap {{ overflow-x:auto; }} table {{ border-collapse:collapse; width:100%; font-size:11px; }}
td,th {{ border:1px solid var(--line); padding:2px 5px; text-align:left; }} .before td,.before th,.after td,.after th {{ white-space:nowrap; }}
.before th {{ background:var(--warn); }} .after th {{ background:#dbe9fa; }} 
.tag {{ color:var(--text2); font-size:9px; }} .two {{ display:grid; grid-template-columns:3fr 2fr; gap:14px; }} .two > div {{ min-width:0; }}
@media (max-width:640px) {{ .two {{ grid-template-columns:1fr; }} }}
.foot {{ color:var(--text2); font-size:.75rem; margin-top:10px; }}
</style></head><body>
<h1>From messy sales log to a spreadsheet you can trust</h1>
<p class="sub">Pear Tree Lane Cider &amp; Preserves (a fictional small producer) · sales log for 2025</p>
<div class="grid">
<div class="tile"><div class="tl">Clean order lines</div><div class="tv">{len(clean):,}</div><div class="tl">from {raw_rows:,} rows over 4 tabs</div></div>
<div class="tile"><div class="tl">2025 sales</div><div class="tv">£{total:,.2f}</div><div class="tl">checked to the penny</div></div>
<div class="tile"><div class="tl">Busiest month</div><div class="tv">{peak.strftime("%B")}</div><div class="tl">Nov + Dec = {nd:.0%} of the year</div></div>
<div class="tile"><div class="tl">Rows for the owner to confirm</div><div class="tv">{flagged}</div><div class="tl">highlighted, not guessed</div></div>
</div>

<h2>Before: the July–September tab as it was</h2>
<div class="wrap"><table class="before">{btable}</table></div>
<h2>After: the same orders in the clean Orders table</h2>
<div class="wrap"><table class="after">{atable}</table></div>

<div class="two"><div>
<h2>What was wrong</h2>
<table>{issues}</table></div>
<div>
<h2>What the owner gets</h2>
<ul>
<li><b>One Orders table</b> instead of four differently laid-out tabs. Line totals are a formula, so typing slips can't creep back in.</li>
<li><b>A Summary sheet</b>: monthly sales by channel and sales by product, all built from formulas that update when new orders are added.</li>
<li><b>A Checks sheet</b> that shows OK when everything adds up.</li>
<li><b>A Cleaning log</b> listing every change, and a <b>Check</b> column marking the {flagged} rows that need a human eye.</li>
</ul>
<h2>Sales by channel</h2>
<table>{"".join(f"<tr><td>{html.escape(c)}</td><td>£{v:,.2f}</td><td>{v / total:.0%}</td></tr>" for c, v in by_ch.items())}</table>
</div></div>
<p class="foot">Data simulated with a fixed seed; no real customers. Checks: all {len(clean):,} cleaned rows match a hidden answer key exactly; the owner's 12 old monthly subtotals reconcile with the clean data; every formula was recalculated independently and matched. By Max Czyz · <a href="mailto:maxpczyz@gmail.com">maxpczyz@gmail.com</a> · <a href="https://www.linkedin.com/in/max-czyz-232076217">LinkedIn</a>.</p>
</body></html>"""
    (OUT / "one_page_summary.html").write_text(page, encoding="utf-8")
    print("Saved", OUT / "one_page_summary.html", "| peak", peak, "| Nov+Dec share", round(nd, 3), "| raw rows", raw_rows)


if __name__ == "__main__":
    main()
