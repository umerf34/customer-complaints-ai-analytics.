import os
import sqlite3

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "complaints.db")
SQL_PATH = os.path.join(ROOT, "sql", "queries.sql")
OUT_DIR = os.path.join(ROOT, "outputs", "sql")


def split_queries(text):
    queries = []
    name = None
    buf = []
    for line in text.splitlines():
        if line.startswith("-- name:"):
            if name and buf:
                queries.append((name, "\n".join(buf).strip()))
            name = line.split(":", 1)[1].strip()
            buf = []
        else:
            buf.append(line)
    if name and buf:
        queries.append((name, "\n".join(buf).strip()))
    return queries


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(SQL_PATH, encoding="utf-8") as f:
        queries = split_queries(f.read())

    con = sqlite3.connect(DB_PATH)
    for name, sql in queries:
        # strip leftover comment-only lines at the top of a block
        df = pd.read_sql_query(sql, con)
        out = os.path.join(OUT_DIR, name + ".csv")
        df.to_csv(out, index=False)
        print("\n==", name, "==")
        print(df.head(12).to_string(index=False))
        print("rows", len(df), "->", out)
    con.close()


if __name__ == "__main__":
    main()
