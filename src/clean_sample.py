import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN_PATH = os.path.join(ROOT, "data", "complaints_sample.csv.gz")
OUT_PATH = os.path.join(ROOT, "data", "complaints_clean.csv.gz")

RENAME = {
    "Date received": "date_received",
    "Product": "product",
    "Sub-product": "sub_product",
    "Issue": "issue",
    "Sub-issue": "sub_issue",
    "Consumer complaint narrative": "narrative",
    "Company public response": "company_public_response",
    "Company": "company",
    "State": "state",
    "ZIP code": "zip_code",
    "Tags": "tags",
    "Submitted via": "submitted_via",
    "Date sent to company": "date_sent_to_company",
    "Company response to consumer": "company_response",
    "Timely response?": "timely",
    "Complaint ID": "complaint_id",
}

PRODUCT_SHORT = {
    "Credit card": "Credit card",
    "Checking or savings account": "Checking / savings",
    "Money transfer, virtual currency, or money service": "Money transfer",
    "Prepaid card": "Prepaid card",
}


def main():
    df = pd.read_csv(IN_PATH, dtype=str)
    df = df.rename(columns=RENAME)

    before = len(df)
    df = df.drop_duplicates(subset=["complaint_id"])
    print("dropped duplicate ids:", before - len(df))

    df["date_received"] = pd.to_datetime(df["date_received"], errors="coerce")
    df["date_sent_to_company"] = pd.to_datetime(df["date_sent_to_company"], errors="coerce")
    df["days_to_company"] = (df["date_sent_to_company"] - df["date_received"]).dt.days

    for col in ["sub_product", "sub_issue", "narrative", "company_public_response",
                "state", "zip_code", "tags", "company_response"]:
        df[col] = df[col].fillna("").str.strip()

    df["state"] = df["state"].replace("", "Unknown")
    df["product_short"] = df["product"].map(PRODUCT_SHORT).fillna(df["product"])
    df["has_narrative"] = df["narrative"].str.len() > 0
    df["narrative_len"] = df["narrative"].str.len()
    df["timely_flag"] = df["timely"].str.strip().str.lower().eq("yes")
    df["older_american"] = df["tags"].str.contains("Older American", case=False)
    df["servicemember"] = df["tags"].str.contains("Servicemember", case=False)
    df["monetary_relief"] = df["company_response"].eq("Closed with monetary relief")
    df["company_disputes"] = df["company_public_response"].str.contains(
        "disputes the facts", case=False
    )
    df["month"] = df["date_received"].dt.to_period("M").astype(str)

    # a few rows can land with a negative day gap if dates are messy
    bad_days = df["days_to_company"].lt(0).sum()
    print("negative days_to_company:", int(bad_days))

    df.to_csv(OUT_PATH, index=False, compression="gzip")
    print("wrote", OUT_PATH, "rows", len(df))
    print(df["product_short"].value_counts().to_string())
    print("narratives", int(df["has_narrative"].sum()))
    print("date range", df["date_received"].min().date(), "to", df["date_received"].max().date())


if __name__ == "__main__":
    main()
