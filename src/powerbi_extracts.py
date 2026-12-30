import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN_PATH = os.path.join(ROOT, "data", "complaints_clean.csv.gz")
SCORE_PATH = os.path.join(ROOT, "outputs", "nlp", "narrative_scores.csv")
SQL_DIR = os.path.join(ROOT, "outputs", "sql")
OUT_DIR = os.path.join(ROOT, "data", "powerbi")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    df = pd.read_csv(CLEAN_PATH)
    scores = pd.read_csv(SCORE_PATH)

    fact = df.drop(columns=["narrative"]).merge(
        scores[["complaint_id", "vader_compound", "sentiment", "topic"]],
        on="complaint_id",
        how="left",
    )
    fact.to_csv(os.path.join(OUT_DIR, "fact_complaints.csv"), index=False)

    pd.read_csv(os.path.join(SQL_DIR, "monthly_trend.csv")).to_csv(
        os.path.join(OUT_DIR, "monthly_product.csv"), index=False
    )
    pd.read_csv(os.path.join(SQL_DIR, "company_timeliness.csv")).to_csv(
        os.path.join(OUT_DIR, "company_timeliness.csv"), index=False
    )
    pd.read_csv(os.path.join(SQL_DIR, "state_breakdown.csv")).to_csv(
        os.path.join(OUT_DIR, "state_breakdown.csv"), index=False
    )
    pd.read_csv(os.path.join(SQL_DIR, "top_issues_rank.csv")).to_csv(
        os.path.join(OUT_DIR, "top_issues.csv"), index=False
    )
    pd.read_csv(os.path.join(SQL_DIR, "untimely_share.csv")).to_csv(
        os.path.join(OUT_DIR, "untimely_share.csv"), index=False
    )

    print("wrote power bi csvs to", OUT_DIR)
    print("fact rows", len(fact))


if __name__ == "__main__":
    main()
