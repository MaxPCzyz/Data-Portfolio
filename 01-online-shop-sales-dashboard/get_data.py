"""Download the UCI 'Online Retail II' dataset and save one combined CSV.

Source: Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning Repository.
https://doi.org/10.24432/C5CG6D  -  licensed CC BY 4.0.

The original workbook has two sheets that overlap: invoices from 1-9 December 2010
appear in both. We keep one copy of each overlapping invoice.
"""
import io
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
RAW = Path(__file__).parent / "data" / "raw"


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    zpath = RAW / "online_retail_II.zip"
    if not zpath.exists():
        print("Downloading (about 45 MB)...")
        urllib.request.urlretrieve(URL, zpath)
    with zipfile.ZipFile(zpath) as z:
        xlsx = z.read("online_retail_II.xlsx")
    print("Reading workbook (takes about a minute)...")
    sheets = pd.read_excel(io.BytesIO(xlsx), sheet_name=None,
                           dtype={"Invoice": str, "StockCode": str})
    first, second = sheets.values()
    overlap = set(first["Invoice"]) & set(second["Invoice"])
    print(f"Invoices appearing in both sheets: {len(overlap):,} "
          f"({second['Invoice'].isin(overlap).sum():,} lines) - keeping one copy")
    second = second[~second["Invoice"].isin(overlap)]
    df = pd.concat([first, second], ignore_index=True)
    df.to_csv(RAW / "online_retail_II_combined.csv", index=False)
    print(f"Saved {len(df):,} lines to {RAW / 'online_retail_II_combined.csv'}")


if __name__ == "__main__":
    main()
