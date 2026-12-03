"""Generate a realistic *messy* sales workbook for a fictional small producer.

"Pear Tree Lane Cider & Preserves" is made up. All orders are simulated with a
fixed random seed, so the output is identical every time. No real people or
businesses appear: online orders have order numbers only, and wholesale
customers are generic made-up shop names.

Outputs
- data/messy_sales_log_2025.xlsx   the "before" workbook (what an owner might really have)
- data/answer_key.csv              the true clean data, used ONLY by verify.py to test the clean-up
"""
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

SEED = 2025
HERE = Path(__file__).parent
DATA = HERE / "data"

PRODUCTS = {  # name: (retail price £, seasonal weights by month 1-12)
    "Dry Cider 500ml": (3.60, [6, 6, 7, 8, 10, 13, 14, 13, 10, 8, 8, 10]),
    "Medium Cider 500ml": (3.80, [7, 7, 8, 9, 11, 14, 15, 14, 11, 9, 9, 11]),
    "Perry 500ml": (4.20, [4, 4, 5, 5, 6, 8, 8, 8, 6, 5, 6, 9]),
    "Apple Juice 750ml": (3.20, [6, 6, 6, 7, 8, 9, 10, 9, 9, 9, 7, 7]),
    "Damson Jam 340g": (4.50, [4, 4, 4, 4, 4, 4, 4, 5, 7, 8, 9, 10]),
    "Hedgerow Chutney 300g": (4.20, [3, 3, 3, 3, 3, 3, 3, 4, 5, 6, 8, 10]),
    "Gift Box (3 bottles)": (14.00, [1, 1, 1, 1, 1, 2, 2, 1, 1, 3, 9, 14]),
}
WHOLESALE_DISCOUNT = 0.70
WHOLESALERS = ["Ledbury Deli (example)", "Ross Farm Shop (example)", "Malvern Larder (example)",
               "Bromyard Stores (example)", "Kington Village Shop (example)"]

NAME_VARIANTS = {
    "Dry Cider 500ml": ["Dry Cider 500ml", "dry cider 500 ml", "DRY CIDER (500ml)", "Dry Cidre 500ml", "Dry cider"],
    "Medium Cider 500ml": ["Medium Cider 500ml", "medium cider", "Med. Cider 500ml", "MEDIUM CIDER 500 ML"],
    "Perry 500ml": ["Perry 500ml", "perry", "Perry (500 ml)", "PERRY 500ML"],
    "Apple Juice 750ml": ["Apple Juice 750ml", "apple juice", "Apple juice 75cl", "AJ 750ml"],
    "Damson Jam 340g": ["Damson Jam 340g", "damson jam", "Damson jam 340 g", "Jam - Damson"],
    "Hedgerow Chutney 300g": ["Hedgerow Chutney 300g", "hedgerow chutney", "Chutney (Hedgerow)", "Hedgerow chutney 300 g"],
    "Gift Box (3 bottles)": ["Gift Box (3 bottles)", "gift box", "Giftbox x3", "GIFT BOX - 3 btl"],
}
CHANNEL_VARIANTS = {
    "Online shop": ["Online shop", "online", "Website", "web", "Online Shop "],
    "Farmers' market": ["Farmers' market", "Market", "Ledbury mkt", "farmers market", "MKT"],
    "Wholesale": ["Wholesale", "trade", "Wholesale ", "WHOLESALE", "Trade account"],
}


def simulate(rng):
    rows = []
    web_no = 1000
    for day in pd.date_range("2025-01-01", "2025-12-31"):
        m = day.month
        # Online: a few orders most days, busier before Christmas
        n_web = rng.poisson(1.2 + (1.8 if m in (11, 12) else 0) + (0.4 if m in (6, 7, 8) else 0))
        for _ in range(n_web):
            web_no += 1
            for prod in pick_products(rng, m, k=rng.integers(1, 4)):
                rows.append(line(f"WEB-{web_no}", day, "Online shop", prod, rng.integers(1, 4), PRODUCTS[prod][0]))
        # Farmers' market every other Saturday
        if day.day_of_week == 5 and (day.isocalendar().week % 2 == 0):
            for i, prod in enumerate(PRODUCTS):
                q = max(0, int(rng.poisson(PRODUCTS[prod][1][m - 1] * 1.6)))
                if q:
                    rows.append(line(f"MKT-{day:%Y%m%d}", day, "Farmers' market", prod, q, PRODUCTS[prod][0]))
        # Wholesale: each shop orders roughly monthly, on a weekday
        if day.day_of_week == 1:
            for shop in WHOLESALERS:
                if rng.random() < 0.23:
                    oid = f"WS-{day:%m%d}-{WHOLESALERS.index(shop) + 1}"
                    for prod in pick_products(rng, m, k=rng.integers(2, 5)):
                        rows.append(line(oid, day, "Wholesale", prod, int(rng.integers(1, 5)) * 6,
                                         round(PRODUCTS[prod][0] * WHOLESALE_DISCOUNT, 2), shop))
    df = pd.DataFrame(rows)
    # A few refunds on online orders (negative quantity on a later date)
    refunds = df[df["channel"] == "Online shop"].sample(12, random_state=SEED).copy()
    refunds["qty"] = -1
    refunds["date"] = refunds["date"] + pd.Timedelta(days=5)
    refunds = refunds[refunds["date"] <= "2025-12-31"]
    df = pd.concat([df, refunds]).sort_values(["date", "order_id"], kind="stable").reset_index(drop=True)
    df["line_total"] = (df["qty"] * df["unit_price"]).round(2)
    return df


def pick_products(rng, month, k):
    names = list(PRODUCTS)
    w = np.array([PRODUCTS[n][1][month - 1] for n in names], float)
    return list(rng.choice(names, size=min(k, len(names)), replace=False, p=w / w.sum()))


def line(oid, day, channel, prod, qty, price, customer=""):
    return {"order_id": oid, "date": day, "channel": channel, "product": prod,
            "qty": int(qty), "unit_price": float(price), "customer": customer}


def messy_date(rng, d, quarter):
    if quarter == 1:
        return d.to_pydatetime()  # real Excel dates
    if quarter == 2:
        return d.strftime("%d/%m/%Y")  # text, UK order
    if quarter == 3:
        return f"{d.day} {d:%b %Y}" if rng.random() < 0.5 else d.strftime("%d-%m-%y")
    return d.to_pydatetime() if rng.random() < 0.6 else d.strftime("%d.%m.%y")


def messy_price(rng, p):
    r = rng.random()
    if r < 0.55:
        return p
    if r < 0.8:
        return f"£{p:.2f}"
    if r < 0.92:
        return f"{p:g} "
    return f"£{p:.2f} ea"


def messy_qty(rng, q):
    r = rng.random()
    if r < 0.8:
        return q
    if r < 0.9:
        return str(q)
    if r < 0.97 and q > 0:
        return f"{q} btl" if q < 6 else f"{q} units"
    return None  # left blank; line total still filled in


def main():
    rng = np.random.default_rng(SEED)
    truth = simulate(rng)
    DATA.mkdir(exist_ok=True)
    truth.assign(date=truth["date"].dt.strftime("%Y-%m-%d")).to_csv(DATA / "answer_key.csv", index=False)

    wb = Workbook()
    wb.remove(wb.active)
    layouts = {
        1: ["Date", "Order", "Channel", "Product", "Quantity", "Price", "Total", "Customer"],
        2: ["Date", "Order", "Channel", "Product", "Quantity", "Price", "Total", "Customer"],
        3: ["Order no.", "Date", "Product", "Channel", "Price", "Qty Sold", "Line Total", "Customer"],
        4: ["Date", "Order", "Channel", "Product", "Quantity", "Price", "Total", "Customer", "Notes"],
    }
    sheet_names = {1: "Jan-Mar", 2: "Apr-Jun", 3: "Jul-Sep", 4: "Oct-Dec 2025"}
    stats = {"duplicates": 0, "typo_totals": 0, "blank_qty": 0, "subtotals": 0, "blank_rows": 0}
    for qtr in (1, 2, 3, 4):
        ws = wb.create_sheet(sheet_names[qtr])
        ws.append(["Pear Tree Lane - sales log 2025" + ("" if qtr != 4 else " (Sam's copy - UPDATED)")])
        ws["A1"].font = Font(bold=True, size=14)
        ws.append([])
        ws.append(layouts[qtr])
        for c in ws[3]:
            c.font = Font(bold=True)
            c.fill = PatternFill("solid", fgColor="FFF2CC")
        part = truth[truth["date"].dt.quarter == qtr]
        prev_month = None
        month_total = 0.0
        for _, r in part.iterrows():
            if prev_month is not None and r["date"].month != prev_month:
                ws.append(["", "", "", f"TOTAL {pd.Timestamp(2025, prev_month, 1):%B}".upper(), "", "", round(month_total, 2)])
                stats["subtotals"] += 1
                month_total = 0.0
            prev_month = r["date"].month
            month_total += r["line_total"]
            total = r["line_total"]
            if rng.random() < 0.03:  # a typing slip in the hand-typed total
                total = round(total * 10, 2) if rng.random() < 0.5 else round(total + 1, 2)
                stats["typo_totals"] += 1
            qty = messy_qty(rng, r["qty"])
            stats["blank_qty"] += qty is None
            rec = {
                "Date": messy_date(rng, r["date"], qtr),
                "Order": r["order_id"], "Order no.": r["order_id"].lower() if rng.random() < 0.3 else r["order_id"],
                "Channel": rng.choice(CHANNEL_VARIANTS[r["channel"]]),
                "Product": rng.choice(NAME_VARIANTS[r["product"]]),
                "Quantity": qty, "Qty Sold": qty,
                "Price": messy_price(rng, r["unit_price"]),
                "Total": total, "Line Total": total,
                "Customer": ("  " + r["customer"] if rng.random() < 0.3 else r["customer"]) or None,
                "Notes": "refund - damaged in post" if r["qty"] < 0 else None,
            }
            values = [rec[h] for h in layouts[qtr]]
            ws.append(values)
            if rng.random() < 0.02:  # pasted twice
                ws.append(values)
                stats["duplicates"] += 1
            if rng.random() < 0.01:
                ws.append([])
                stats["blank_rows"] += 1
        ws.append(["", "", "", f"TOTAL {pd.Timestamp(2025, prev_month, 1):%B}".upper(), "", "", round(month_total, 2)])
        stats["subtotals"] += 1
        for col, w in zip("ABCDEFGHI", (14, 12, 16, 26, 10, 10, 11, 26, 24)):
            ws.column_dimensions[col].width = w
    wb.save(DATA / "messy_sales_log_2025.xlsx")
    print(f"True lines: {len(truth):,}; true total £{truth['line_total'].sum():,.2f}")
    print("Mess injected:", stats)


if __name__ == "__main__":
    main()
