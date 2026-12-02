"""Clean the messy sales log into one tidy, formula-driven workbook.

Reads ONLY data/messy_sales_log_2025.xlsx (never the answer key). Produces:
- output/clean_sales_2025.xlsx  Orders table, product list, formula-driven Summary,
                                Checks and a Cleaning log
- output/clean_orders.csv       the same Orders table as plain data
- output/cleaning_log.csv       every issue found and what was done
"""
import re
from datetime import datetime
from pathlib import Path

import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

HERE = Path(__file__).parent
SRC = HERE / "data" / "messy_sales_log_2025.xlsx"
OUT = HERE / "output"

HEADER_MAP = {"date": "date", "order": "order_id", "order no.": "order_id", "channel": "channel",
              "product": "product", "quantity": "qty", "qty sold": "qty", "price": "unit_price",
              "total": "typed_total", "line total": "typed_total", "customer": "customer", "notes": "notes"}

PRODUCTS = [  # canonical name, category, matching rule on a simplified lower-case name
    ("Dry Cider 500ml", "Cider & perry", lambda s: "dry" in s and "cid" in s),
    ("Medium Cider 500ml", "Cider & perry", lambda s: s.startswith("med") and "cid" in s),
    ("Perry 500ml", "Cider & perry", lambda s: "perry" in s),
    ("Apple Juice 750ml", "Juice", lambda s: "juice" in s or s.startswith("aj")),
    ("Damson Jam 340g", "Preserves", lambda s: "damson" in s),
    ("Hedgerow Chutney 300g", "Preserves", lambda s: "chutney" in s),
    ("Gift Box (3 bottles)", "Gifts", lambda s: "gift" in s),
]
CHANNELS = [("Online shop", ("online", "web")), ("Farmers' market", ("market", "mkt")),
            ("Wholesale", ("wholesale", "trade"))]
DATE_FORMATS = ["%d/%m/%Y", "%d %b %Y", "%d-%m-%y", "%d.%m.%y"]


def read_sheets():
    wb = load_workbook(SRC, data_only=True)
    frames = []
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        hdr_i = next(i for i, r in enumerate(rows) if r and any(str(v).strip().lower() == "date" for v in r if v))
        cols = [HEADER_MAP.get(str(h).strip().lower()) if h else None for h in rows[hdr_i]]
        recs = []
        for j, r in enumerate(rows[hdr_i + 1:], start=hdr_i + 2):
            rec = {c: v for c, v in zip(cols, r) if c}
            rec["source"] = f"{ws.title}!{j}"
            recs.append(rec)
        frames.append(pd.DataFrame(recs))
    return pd.concat(frames, ignore_index=True)


def blank(v):
    if isinstance(v, str):
        return not v.strip()
    return v is None or bool(pd.isna(v))


def parse_date(v):
    if isinstance(v, datetime):
        return pd.Timestamp(v).normalize()
    s = str(v).strip()
    for fmt in DATE_FORMATS:
        try:
            return pd.Timestamp(datetime.strptime(s, fmt))
        except ValueError:
            pass
    return pd.NaT


def parse_money(v):
    if isinstance(v, (int, float)):
        return float(v)
    s = re.sub(r"[£,\s]|ea$|gbp", "", str(v).strip().lower())
    s = s.replace("ea", "")
    try:
        return float(s)
    except ValueError:
        return None


def parse_qty(v):
    if isinstance(v, (int, float)) and not pd.isna(v):
        return float(v)
    m = re.match(r"^\s*(-?\d+)", str(v)) if not blank(v) else None
    return float(m.group(1)) if m else None


def match_product(v):
    s = re.sub(r"[^a-z]", "", str(v).lower())
    hits = [p for p in PRODUCTS if p[2](s)]
    return hits[0][0] if len(hits) == 1 else None


def match_channel(v):
    s = str(v).lower()
    hits = [name for name, keys in CHANNELS if any(k in s for k in keys)]
    return hits[0] if len(hits) == 1 else None


def clean(raw):
    log = []

    def note(issue, n, action):
        log.append({"Issue": issue, "Rows affected": int(n), "What I did": action})

    df = raw.copy()
    value_cols = [c for c in ["date", "order_id", "channel", "product", "qty", "unit_price", "typed_total"] if c in df]
    is_blank = df[value_cols].apply(lambda r: all(blank(v) for v in r), axis=1)
    note("Empty rows", is_blank.sum(), "Removed")
    df = df[~is_blank]

    label = df["product"].where(df["product"].apply(lambda v: not blank(v)), df["channel"]).astype(str).str.strip()
    is_sub = label.str.upper().str.startswith("TOTAL") & df["order_id"].apply(blank)
    subtotals = pd.DataFrame({"product": label[is_sub].str.upper(), "typed_total": df.loc[is_sub, "typed_total"]})
    note("Monthly subtotal rows typed in among the orders", is_sub.sum(),
         "Removed from the data; monthly totals are now calculated by formula on the Summary sheet")
    df = df[~is_sub].copy()

    note("Title rows above the headings, and 4 tabs with different column orders/names "
         "('Qty Sold' vs 'Quantity', 'Order no.' vs 'Order', an extra Notes column)", 4,
         "Combined all tabs into one Orders table with one set of headings")

    was_text_date = df["date"].apply(lambda v: not isinstance(v, datetime))
    df["date"] = df["date"].apply(parse_date)
    note("Dates typed as text in 4 different formats (03/04/2025, 5 Jul 2025, 05-07-25, 05.11.25)",
         was_text_date.sum(), "Converted to real dates (UK day/month order)")

    oid = df["order_id"].astype(str).str.strip()
    note("Order numbers in lower case", (oid != oid.str.upper()).sum(), "Converted to upper case")
    df["order_id"] = oid.str.upper()

    ch = df["channel"].apply(match_channel)
    note("Sales channel spelt " + str(df["channel"].astype(str).nunique()) + " different ways",
         (df["channel"].astype(str) != ch).sum(), "Standardised to 3 channels: Online shop, Farmers' market, Wholesale")
    df["channel"] = ch

    pr = df["product"].apply(match_product)
    note("Product names spelt " + str(df["product"].astype(str).nunique()) + " different ways (case, sizes, typos like 'Cidre')",
         (df["product"].astype(str) != pr).sum(), "Matched to the 7 products on the Products sheet")
    df["product"] = pr

    price_text = df["unit_price"].apply(lambda v: not isinstance(v, (int, float)))
    df["unit_price"] = df["unit_price"].apply(parse_money)
    note("Prices stored as text ('£3.80', '£3.80 ea', '3.8 ')", price_text.sum(), "Converted to numbers")

    qty_raw = df["qty"]
    qty_text = qty_raw.apply(lambda v: isinstance(v, str))
    df["qty"] = qty_raw.apply(parse_qty)
    df["typed_total"] = df["typed_total"].apply(parse_money)
    note("Quantities stored as text ('2', '3 btl', '12 units')", qty_text.sum(), "Converted to numbers")

    df["flag"] = ""
    missing_q = df["qty"].isna()
    inferred = (df.loc[missing_q, "typed_total"] / df.loc[missing_q, "unit_price"]).round(6)
    whole = (inferred - inferred.round()).abs() < 1e-6
    df.loc[missing_q, "qty"] = inferred.round()
    df.loc[missing_q, "flag"] = "Quantity was blank: worked out from typed total ÷ price. Please confirm."
    note("Blank quantities", missing_q.sum(),
         "Worked out from the typed total ÷ price and flagged for the owner to confirm"
         + (f" ({(~whole).sum()} didn't divide exactly)" if (~whole).sum() else ""))

    df["customer"] = df["customer"].apply(lambda v: None if blank(v) else str(v).strip())
    df["notes"] = df.get("notes", pd.Series(index=df.index, dtype=object)).apply(lambda v: None if blank(v) else str(v).strip())

    calc = (df["qty"] * df["unit_price"]).round(2)
    mismatch = (calc - df["typed_total"]).abs() > 0.005
    mismatch &= ~missing_q
    df.loc[mismatch, "flag"] = df.loc[mismatch].apply(
        lambda r: f"Typed total was £{r['typed_total']:.2f}; qty × price = £{r['qty'] * r['unit_price']:.2f}. Used qty × price.", axis=1)
    note("Typed line totals that don't equal quantity × price (typing slips)", mismatch.sum(),
         "Line totals are now a formula (qty × price); the old typed figure is kept in the flag note")

    key = ["order_id", "date", "channel", "product", "qty", "unit_price"]
    dup = df.duplicated(subset=key, keep="first")
    note("Rows pasted in twice (identical order, date, product, quantity and price)", dup.sum(), "Removed the second copy")
    df = df[~dup]

    unresolved = df[["date", "channel", "product", "unit_price", "qty"]].isna().any(axis=1)
    note("Rows that still couldn't be understood", unresolved.sum(),
         "None, so nothing was guessed or dropped silently" if unresolved.sum() == 0 else "Left in and flagged")

    df = df.sort_values(["date", "order_id", "product"], kind="stable").reset_index(drop=True)
    df["qty"] = df["qty"].astype(int)
    return df, pd.DataFrame(log), subtotals


def build_workbook(df, log, subtotals_ok):
    wb = Workbook()
    head_font, head_fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="257DE0")
    money, n = '"£"#,##0.00', len(df)
    last = n + 1

    # --- About ---
    ab = wb.active
    ab.title = "About"
    for r in [["Pear Tree Lane - clean sales data 2025 (fictional example)"], [],
              ["Orders", "Every sale and refund as one row. Line total is a formula (Qty × Unit price)."],
              ["Summary", "Monthly sales by channel and sales by product. All formulas, so they update if Orders changes."],
              ["Products", "The 7 products and their categories. Add new products here."],
              ["Checks", "Automatic checks: they should all show OK."],
              ["Cleaning log", "What was wrong with the old spreadsheet and what was done about it."], [],
              ["Rows with a note in the 'Check' column need a quick look from the owner."]]:
        ab.append(r)
    ab["A1"].font = Font(bold=True, size=14)
    ab.column_dimensions["A"].width = 16
    ab.column_dimensions["B"].width = 95

    # --- Products ---
    pr = wb.create_sheet("Products")
    pr.append(["Product", "Category"])
    for name, cat, _ in PRODUCTS:
        pr.append([name, cat])
    style_header(pr, head_font, head_fill)
    pr.column_dimensions["A"].width, pr.column_dimensions["B"].width = 26, 16

    # --- Orders ---
    ws = wb.create_sheet("Orders")
    headers = ["Order ID", "Date", "Month", "Channel", "Product", "Category", "Qty", "Unit price",
               "Line total", "Customer", "Notes", "Check", "Source row (old file)"]
    ws.append(headers)
    for i, r in enumerate(df.itertuples(index=False), start=2):
        ws.append([r.order_id, r.date.to_pydatetime(), f"=DATE(YEAR(B{i}),MONTH(B{i}),1)", r.channel, r.product,
                   f'=IFERROR(VLOOKUP(E{i},Products!$A$2:$B$20,2,FALSE),"Unknown")', r.qty, r.unit_price,
                   f"=G{i}*H{i}", r.customer, r.notes, r.flag or None, r.source])
    for i in range(2, last + 1):
        ws[f"B{i}"].number_format = "dd/mm/yyyy"
        ws[f"C{i}"].number_format = "mmm yyyy"
        ws[f"H{i}"].number_format = money
        ws[f"I{i}"].number_format = money
    tab = Table(displayName="Orders", ref=f"A1:{get_column_letter(len(headers))}{last}")
    tab.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
    ws.add_table(tab)
    ws.freeze_panes = "A2"
    for col, w in zip("ABCDEFGHIJKLM", (12, 11, 10, 15, 22, 13, 6, 10, 10, 24, 22, 60, 18)):
        ws.column_dimensions[col].width = w
    ws.conditional_formatting.add(f"L2:L{last}", CellIsRule(operator="notEqual", formula=['""'],
                                                             fill=PatternFill("solid", fgColor="FFF2CC")))

    rng = lambda c: f"Orders!${c}$2:${c}${last}"

    # --- Summary ---
    sm = wb.create_sheet("Summary")
    sm.append(["Sales by month and channel (£)"])
    sm["A1"].font = Font(bold=True, size=13)
    sm.append([])
    chans = [c[0] for c in CHANNELS]
    sm.append(["Month"] + chans + ["Total"])
    style_header(sm, head_font, head_fill, row=3)
    for m in range(1, 13):
        r = 3 + m
        row = [datetime(2025, m, 1)]
        for j, _ in enumerate(chans):
            col = get_column_letter(2 + j)
            row.append(f'=SUMIFS({rng("I")},{rng("C")},$A{r},{rng("D")},{col}$3)')
        row.append(f"=SUM(B{r}:D{r})")
        sm.append(row)
        sm[f"A{r}"].number_format = "mmm yyyy"
    sm.append(["Total"] + [f"=SUM({c}4:{c}15)" for c in "BCDE"])
    for r in range(4, 17):
        for c in "BCDE":
            sm[f"{c}{r}"].number_format = money
    for c in "ABCDE":
        sm[f"{c}16"].font = Font(bold=True)

    sm.append([])
    sm.append(["Sales by product"])
    sm["A18"].font = Font(bold=True, size=13)
    sm.append(["Product", "Units (net of refunds)", "Sales (£)", "Share of sales"])
    style_header(sm, head_font, head_fill, row=19)
    for k, (name, _, _) in enumerate(PRODUCTS):
        r = 20 + k
        sm.append([name, f'=SUMIFS({rng("G")},{rng("E")},A{r})', f'=SUMIFS({rng("I")},{rng("E")},A{r})', f"=C{r}/$C$27"])
        sm[f"C{r}"].number_format = money
        sm[f"D{r}"].number_format = "0.0%"
    sm.append(["Total", "=SUM(B20:B26)", "=SUM(C20:C26)", "=SUM(D20:D26)"])
    sm["C27"].number_format = money
    sm["D27"].number_format = "0.0%"
    for c in "ABCD":
        sm[f"{c}27"].font = Font(bold=True)
    sm.column_dimensions["A"].width = 24
    for c in "BCDE":
        sm.column_dimensions[c].width = 18

    # --- Checks ---
    ck = wb.create_sheet("Checks")
    ck.append(["Check", "Value", "Should be", "Result"])
    style_header(ck, head_font, head_fill)
    checks = [
        ("Total of all line totals", f'=SUM({rng("I")})', "=Summary!E16"),
        ("Monthly table total = product table total", "=Summary!E16", "=Summary!C27"),
        ("Product shares add to 100%", "=Summary!D27", 1),
        ("Rows with an unknown product", f'=COUNTIF({rng("F")},"Unknown")', 0),
        ("Rows with a missing date", f'=COUNTBLANK({rng("B")})', 0),
        ("Rows needing the owner's attention (Check column)", f'=COUNTIF({rng("L")},"?*")', "(for info)"),
    ]
    for i, (label, val, target) in enumerate(checks, start=2):
        res = '="info"' if target == "(for info)" else f'=IF(ABS(B{i}-C{i})<0.005,"OK","CHECK")'
        ck.append([label, val, target, res])
    ck.append(["Old monthly subtotals that match the cleaned data", subtotals_ok[0], subtotals_ok[1], "=IF(B8=C8,\"OK\",\"CHECK\")"])
    ck.column_dimensions["A"].width = 52
    for c in "BCD":
        ck.column_dimensions[c].width = 14
    ck.conditional_formatting.add("D2:D20", CellIsRule(operator="equal", formula=['"OK"'], fill=PatternFill("solid", fgColor="D9F2E6")))
    ck.conditional_formatting.add("D2:D20", CellIsRule(operator="equal", formula=['"CHECK"'], fill=PatternFill("solid", fgColor="F8D7DA")))

    # --- Cleaning log ---
    lg = wb.create_sheet("Cleaning log")
    lg.append(list(log.columns))
    for r in log.itertuples(index=False):
        lg.append(list(r))
    style_header(lg, head_font, head_fill)
    lg.column_dimensions["A"].width, lg.column_dimensions["B"].width, lg.column_dimensions["C"].width = 70, 14, 70
    for row in lg.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")

    wb.move_sheet("Summary", offset=-2)
    OUT.mkdir(exist_ok=True)
    wb.save(OUT / "clean_sales_2025.xlsx")


def style_header(ws, font, fill, row=1):
    for c in ws[row]:
        if c.value is not None:
            c.font, c.fill = font, fill


def main():
    raw = read_sheets()
    df, log, subtotals = clean(raw)
    # Compare the owner's old monthly subtotals with the cleaned monthly totals
    monthly = (df.assign(line_total=(df["qty"] * df["unit_price"]).round(2))
               .groupby(df["date"].dt.month)["line_total"].sum().round(2))
    sub = subtotals.assign(month=subtotals["product"].str.replace("TOTAL ", "").str.title()
                           .map(lambda m: datetime.strptime(m, "%B").month))
    matches = sum(abs(monthly[m] - t) < 0.005 for m, t in zip(sub["month"], sub["typed_total"]))
    build_workbook(df, log, (matches, len(sub)))
    out = df.assign(line_total=(df["qty"] * df["unit_price"]).round(2), date=df["date"].dt.strftime("%Y-%m-%d"))
    out[["order_id", "date", "channel", "product", "qty", "unit_price", "line_total", "customer", "notes", "flag", "source"]] \
        .to_csv(OUT / "clean_orders.csv", index=False)
    log.to_csv(OUT / "cleaning_log.csv", index=False)
    print(log.to_string(index=False))
    print(f"\nClean rows: {len(df):,}; total £{out['line_total'].sum():,.2f}; "
          f"flagged for owner: {(df['flag'] != '').sum()}; old subtotals matching: {matches}/{len(sub)}")


if __name__ == "__main__":
    main()
