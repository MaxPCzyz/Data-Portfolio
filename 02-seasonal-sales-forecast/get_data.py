"""Download the ONS monthly series J598 and save it as a tidy CSV.

J598: Retail Sales Index, value, not seasonally adjusted, non-store retailing
(online and mail-order sellers), small businesses. Source: Office for National
Statistics, licensed under the Open Government Licence v3.0.

ONS revises recent months, so a fresh download may differ slightly from the
snapshot in data/j598_snapshot.csv that the report was built from.
"""
import io
import sys
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd

URL = "https://www.ons.gov.uk/generator?format=csv&uri=/businessindustryandtrade/retailindustry/timeseries/j598/drsi"
OUT = Path(__file__).parent / "data" / "j598_snapshot.csv"


def main():
    if OUT.exists() and "--refresh" not in sys.argv:
        print(f"{OUT} already exists; run with --refresh to download again.")
        return
    req = urllib.request.Request(URL, headers={"User-Agent": "portfolio-forecast-example"})
    text = urllib.request.urlopen(req).read().decode("utf-8")
    raw = pd.read_csv(io.StringIO(text), header=None, names=["period", "value"])
    monthly = raw[raw["period"].str.match(r"^\d{4} [A-Z]{3}$")].copy()
    monthly["month"] = pd.to_datetime(monthly["period"], format="%Y %b").dt.strftime("%Y-%m")
    monthly["value"] = monthly["value"].astype(float)
    OUT.parent.mkdir(exist_ok=True)
    monthly[["month", "value"]].to_csv(OUT, index=False)
    (OUT.parent / "j598_downloaded_on.txt").write_text(date.today().isoformat() + "\n", encoding="utf-8")
    print(f"Saved {len(monthly)} months ({monthly['month'].iat[0]} to {monthly['month'].iat[-1]}) to {OUT}")


if __name__ == "__main__":
    main()
