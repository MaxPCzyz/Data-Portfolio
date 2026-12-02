"""Independent checks on the clean-up.

1. Row-by-row comparison of output/clean_orders.csv with the answer key that
   make_messy.py saved (the cleaner never reads the answer key).
2. Recalculate every formula in output/clean_sales_2025.xlsx with LibreOffice
   (headless) and compare the Summary and Checks sheets with pandas.

Needs LibreOffice installed for step 2 ('soffice' on the PATH); skipped otherwise.
"""
import shutil
import subprocess
import tempfile
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

HERE = Path(__file__).parent
KEY = ["order_id", "date", "channel", "product", "qty", "unit_price"]


def compare_with_answer_key():
    truth = pd.read_csv(HERE / "data" / "answer_key.csv")
    clean = pd.read_csv(HERE / "output" / "clean_orders.csv")
    assert not truth.duplicated(KEY).any(), "answer key rows are not unique on the key"
    m = truth.merge(clean, on=KEY, how="outer", indicator=True, suffixes=("_true", "_clean"))
    only_truth, only_clean = (m["_merge"] == "left_only").sum(), (m["_merge"] == "right_only").sum()
    both = m[m["_merge"] == "both"]
    total_diff = abs(clean["line_total"].sum() - truth["line_total"].sum())
    print(f"Answer key rows: {len(truth):,} | cleaned rows: {len(clean):,} | matched exactly: {len(both):,}")
    print(f"Missing from clean: {only_truth} | extra in clean: {only_clean} | total difference: £{total_diff:.2f}")
    assert only_truth == 0 and only_clean == 0 and total_diff < 0.005
    return clean


def recalc_with_libreoffice(clean):
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        print("LibreOffice not found - skipping formula recalculation check")
        return
    src = HERE / "output" / "clean_sales_2025.xlsx"
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([soffice, "--headless", "--calc", "--convert-to", "xlsx", "--outdir", tmp, str(src)],
                       check=True, capture_output=True)
        wb = load_workbook(Path(tmp) / src.name, data_only=True)
    sm, ck = wb["Summary"], wb["Checks"]

    clean["month"] = pd.to_datetime(clean["date"]).dt.month
    expect = clean.pivot_table(index="month", columns="channel", values="line_total", aggfunc="sum").fillna(0)
    chans = [sm.cell(3, c).value for c in (2, 3, 4)]
    worst = 0.0
    for m in range(1, 13):
        for j, ch in enumerate(chans):
            worst = max(worst, abs(sm.cell(3 + m, 2 + j).value - expect.loc[m, ch]))
    assert worst < 0.005, worst
    assert abs(sm["E16"].value - clean["line_total"].sum()) < 0.005
    by_prod = clean.groupby("product")[["qty", "line_total"]].sum()
    for r in range(20, 27):
        name = sm.cell(r, 1).value
        assert sm.cell(r, 2).value == by_prod.loc[name, "qty"]
        assert abs(sm.cell(r, 3).value - by_prod.loc[name, "line_total"]) < 0.005
    results = [(ck.cell(r, 1).value, ck.cell(r, 2).value, ck.cell(r, 4).value) for r in range(2, ck.max_row + 1)]
    for label, val, res in results:
        print(f"  Checks sheet: {label}: {val} -> {res}")
    assert all(res in ("OK", "info") for _, _, res in results)
    print(f"Formulas recalculated by LibreOffice: Summary matches pandas (largest difference £{worst:.4f}); "
          f"grand total £{sm['E16'].value:,.2f}")


if __name__ == "__main__":
    recalc_with_libreoffice(compare_with_answer_key())
    print("All checks passed.")
