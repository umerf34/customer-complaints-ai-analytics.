import os
import sqlite3

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN_PATH = os.path.join(ROOT, "data", "complaints_clean.csv.gz")
DB_PATH = os.path.join(ROOT, "data", "complaints.db")
SCHEMA_PATH = os.path.join(ROOT, "sql", "schema.sql")


def main():
    df = pd.read_csv(CLEAN_PATH)
    df["date_received"] = pd.to_datetime(df["date_received"]).dt.strftime("%Y-%m-%d")
    df["date_sent_to_company"] = pd.to_datetime(df["date_sent_to_company"]).dt.strftime("%Y-%m-%d")

    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    con = sqlite3.connect(DB_PATH)
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        con.executescript(f.read())

    cols = [
        "complaint_id", "date_received", "date_sent_to_company", "month",
        "product", "product_short", "sub_product", "issue", "sub_issue",
        "company", "state", "zip_code", "tags", "submitted_via",
        "company_response", "company_public_response", "timely",
        "days_to_company", "has_narrative", "narrative_len",
        "timely_flag", "older_american", "servicemember",
        "monetary_relief", "company_disputes", "narrative",
    ]
    df[cols].to_sql("complaints", con, if_exists="append", index=False)
    con.execute("CREATE INDEX idx_product ON complaints(product_short)")
    con.execute("CREATE INDEX idx_month ON complaints(month)")
    con.execute("CREATE INDEX idx_company ON complaints(company)")
    con.execute("CREATE INDEX idx_state ON complaints(state)")
    con.commit()
    n = con.execute("SELECT COUNT(*) FROM complaints").fetchone()[0]
    con.close()
    print("loaded", n, "rows into", DB_PATH)


if __name__ == "__main__":
    main()
