# Pull a recent CFPB sample with narratives.
# Live API dropped narrative text in Aug 2026; published narratives sit in the FOIA archive.

import csv
import gzip
import io
import json
import os
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "data", "raw")
OUT_PATH = os.path.join(ROOT, "data", "complaints_sample.csv.gz")

PRODUCTS = {
    "Credit card",
    "Checking or savings account",
    "Money transfer, virtual currency, or money service",
    "Prepaid card",
}

# March-June 2026. July is left out on purpose: narrative volume drops
# right before CFPB stopped publishing new narratives in August.
ARCHIVES = [
    (
        "https://files.consumerfinance.gov/f/documents/CCDB_Export_16_March_2026.zip",
        "CCDB_Export_16_March_2026.zip",
    ),
    (
        "https://files.consumerfinance.gov/f/documents/CCDB_Export_17_April_2026.zip",
        "CCDB_Export_17_April_2026.zip",
    ),
    (
        "https://files.consumerfinance.gov/f/documents/CCDB_Export_18_May_2026.zip",
        "CCDB_Export_18_May_2026.zip",
    ),
    (
        "https://files.consumerfinance.gov/f/documents/CCDB_Export_19_June_2026.zip",
        "CCDB_Export_19_June_2026.zip",
    ),
]

API_URL = (
    "https://www.consumerfinance.gov/data-research/consumer-complaints/"
    "search/api/v1/?size=1&no_aggs=true"
)


def download(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        print("already have", os.path.basename(dest))
        return
    print("downloading", url)
    urllib.request.urlretrieve(url, dest)


def check_live_api():
    # Confirms the public API is up. Narratives are no longer in this feed.
    try:
        with urllib.request.urlopen(API_URL, timeout=60) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        total = payload["hits"]["total"]["value"]
        keys = sorted(payload["hits"]["hits"][0]["_source"].keys())
        print("live API records:", total)
        print("live API fields:", ", ".join(keys))
        if "complaint_what_happened" not in keys:
            print("note: live API has no narrative field, using FOIA archive")
    except Exception as exc:
        print("live API check failed:", exc)


def rows_from_zip(zip_path):
    with zipfile.ZipFile(zip_path) as zf:
        csv_name = [n for n in zf.namelist() if n.lower().endswith(".csv")][0]
        with zf.open(csv_name) as raw:
            text = io.TextIOWrapper(raw, encoding="utf-8", newline="")
            reader = csv.DictReader(text)
            for row in reader:
                if row["Product"] in PRODUCTS:
                    yield reader.fieldnames, row


def main():
    os.makedirs(RAW_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    check_live_api()

    fieldnames = None
    kept = 0
    with_narr = 0

    with gzip.open(OUT_PATH, "wt", encoding="utf-8", newline="") as out:
        writer = None
        for url, fname in ARCHIVES:
            zip_path = os.path.join(RAW_DIR, fname)
            download(url, zip_path)
            month_kept = 0
            for fields, row in rows_from_zip(zip_path):
                if writer is None:
                    fieldnames = fields
                    writer = csv.DictWriter(out, fieldnames=fieldnames)
                    writer.writeheader()
                writer.writerow(row)
                kept += 1
                month_kept += 1
                if (row.get("Consumer complaint narrative") or "").strip():
                    with_narr += 1
            print(fname, "kept", month_kept)

    print("wrote", OUT_PATH)
    print("rows", kept, "with narrative", with_narr)


if __name__ == "__main__":
    main()
