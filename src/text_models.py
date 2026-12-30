import json
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import train_test_split
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN_PATH = os.path.join(ROOT, "data", "complaints_clean.csv.gz")
OUT_DIR = os.path.join(ROOT, "outputs", "nlp")
IMG_DIR = os.path.join(ROOT, "images")

MIN_ISSUE_N = 150


def clean_text(text):
    text = str(text).lower()
    # CFPB redacts names, dates, and account numbers as XX / XXXX
    text = re.sub(r"x{2,}", " ", text)
    text = re.sub(r"[^a-z\s]", " ", text)
    text = re.sub(r"\bxx+\b", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def fit_classifier(texts, labels, name):
    x_train, x_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.2, random_state=42, stratify=labels
    )
    vec = TfidfVectorizer(
        max_features=20000,
        ngram_range=(1, 2),
        min_df=5,
        stop_words="english",
    )
    xtr = vec.fit_transform(x_train)
    xte = vec.transform(x_test)
    clf = LogisticRegression(max_iter=200, class_weight="balanced")
    clf.fit(xtr, y_train)
    pred = clf.predict(xte)

    acc = accuracy_score(y_test, pred)
    macro = f1_score(y_test, pred, average="macro")
    labels_sorted = sorted(pd.unique(labels))
    cm = confusion_matrix(y_test, pred, labels=labels_sorted)
    report = classification_report(y_test, pred, output_dict=True, zero_division=0)

    print(name, "accuracy", round(acc, 3), "macro F1", round(macro, 3))
    return {
        "accuracy": round(float(acc), 4),
        "macro_f1": round(float(macro), 4),
        "n_train": int(len(y_train)),
        "n_test": int(len(y_test)),
        "labels": labels_sorted,
        "confusion_matrix": cm.tolist(),
        "report": report,
        "y_test": y_test,
        "pred": pred,
        "vectorizer": vec,
        "model": clf,
    }


def plot_confusion(labels, cm, path, title):
    fig, ax = plt.subplots(figsize=(8, 6.5))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))
    short = [lab if len(lab) < 28 else lab[:25] + "..." for lab in labels]
    ax.set_xticklabels(short, rotation=45, ha="right", fontsize=8)
    ax.set_yticklabels(short, fontsize=8)
    ax.set_xlabel("predicted")
    ax.set_ylabel("actual")
    ax.set_title(title)
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center", fontsize=7)
    fig.colorbar(im, ax=ax, fraction=0.046)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close()


def sentiment_label(score):
    if score >= 0.05:
        return "positive"
    if score <= -0.05:
        return "negative"
    return "neutral"


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(IMG_DIR, exist_ok=True)

    df = pd.read_csv(CLEAN_PATH)
    narr = df[df["has_narrative"] == True].copy()
    narr["clean_text"] = narr["narrative"].map(clean_text)
    narr = narr[narr["clean_text"].str.len() >= 20].copy()
    print("narratives used", len(narr))

    product = fit_classifier(narr["clean_text"], narr["product_short"], "product")
    plot_confusion(
        product["labels"],
        np.array(product["confusion_matrix"]),
        os.path.join(IMG_DIR, "confusion_product.png"),
        "Product classifier confusion matrix",
    )

    issue_counts = narr["issue"].value_counts()
    keep_issues = set(issue_counts[issue_counts >= MIN_ISSUE_N].index)
    narr["issue_model"] = narr["issue"].where(narr["issue"].isin(keep_issues), "Other")
    issue = fit_classifier(narr["clean_text"], narr["issue_model"], "issue")
    plot_confusion(
        issue["labels"],
        np.array(issue["confusion_matrix"]),
        os.path.join(IMG_DIR, "confusion_issue.png"),
        "Issue classifier confusion matrix",
    )

    analyzer = SentimentIntensityAnalyzer()
    narr["vader_compound"] = narr["narrative"].map(
        lambda t: analyzer.polarity_scores(str(t))["compound"]
    )
    narr["sentiment"] = narr["vader_compound"].map(sentiment_label)

    sent_by_product = (
        narr.groupby("product_short")
        .agg(
            narratives=("complaint_id", "count"),
            avg_compound=("vader_compound", "mean"),
            negative_pct=("sentiment", lambda s: 100.0 * (s == "negative").mean()),
            neutral_pct=("sentiment", lambda s: 100.0 * (s == "neutral").mean()),
            positive_pct=("sentiment", lambda s: 100.0 * (s == "positive").mean()),
        )
        .reset_index()
    )
    sent_by_product["avg_compound"] = sent_by_product["avg_compound"].round(3)
    for col in ["negative_pct", "neutral_pct", "positive_pct"]:
        sent_by_product[col] = sent_by_product[col].round(1)
    sent_by_product.to_csv(os.path.join(OUT_DIR, "sentiment_by_product.csv"), index=False)
    print(sent_by_product.to_string(index=False))

    fig, ax = plt.subplots(figsize=(8, 4.5))
    order = sent_by_product.sort_values("avg_compound")
    ax.barh(order["product_short"], order["avg_compound"], color="#4c6a8a")
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_xlabel("average VADER compound score")
    ax.set_title("Narrative sentiment by product")
    fig.tight_layout()
    fig.savefig(os.path.join(IMG_DIR, "sentiment_by_product.png"), dpi=140)
    plt.close()

    # topics on the cleaned narratives
    topic_vec = TfidfVectorizer(
        max_features=8000,
        min_df=8,
        max_df=0.6,
        stop_words="english",
        ngram_range=(1, 2),
    )
    tfidf = topic_vec.fit_transform(narr["clean_text"])
    n_topics = 8
    nmf = NMF(n_components=n_topics, random_state=42, init="nndsvda", max_iter=400)
    topic_w = nmf.fit_transform(tfidf)
    narr["topic"] = topic_w.argmax(axis=1)
    terms = np.array(topic_vec.get_feature_names_out())

    topic_rows = []
    fig, axes = plt.subplots(2, 4, figsize=(14, 7))
    for i, ax in enumerate(axes.ravel()):
        top_idx = nmf.components_[i].argsort()[-8:]
        top_terms = terms[top_idx]
        top_weights = nmf.components_[i][top_idx]
        topic_rows.append({
            "topic": i,
            "n_complaints": int((narr["topic"] == i).sum()),
            "top_terms": ", ".join(top_terms[::-1]),
        })
        ax.barh(top_terms, top_weights, color="#6b8f71")
        ax.set_title("topic " + str(i), fontsize=10)
        ax.tick_params(axis="y", labelsize=8)
    fig.suptitle("NMF topics from complaint narratives")
    fig.tight_layout()
    fig.savefig(os.path.join(IMG_DIR, "topic_terms.png"), dpi=140)
    plt.close()

    topics = pd.DataFrame(topic_rows)
    topics.to_csv(os.path.join(OUT_DIR, "topics.csv"), index=False)
    print(topics.to_string(index=False))

    scored = narr[[
        "complaint_id", "product_short", "issue", "company", "state",
        "vader_compound", "sentiment", "topic",
    ]].copy()
    scored.to_csv(os.path.join(OUT_DIR, "narrative_scores.csv"), index=False)

    metrics = {
        "narratives_used": int(len(narr)),
        "product_model": {
            "accuracy": product["accuracy"],
            "macro_f1": product["macro_f1"],
            "n_train": product["n_train"],
            "n_test": product["n_test"],
            "labels": product["labels"],
            "confusion_matrix": product["confusion_matrix"],
        },
        "issue_model": {
            "accuracy": issue["accuracy"],
            "macro_f1": issue["macro_f1"],
            "n_train": issue["n_train"],
            "n_test": issue["n_test"],
            "min_issue_n": MIN_ISSUE_N,
            "labels": issue["labels"],
            "confusion_matrix": issue["confusion_matrix"],
        },
        "sentiment_overall": {
            "avg_compound": round(float(narr["vader_compound"].mean()), 3),
            "negative_pct": round(float(100.0 * (narr["sentiment"] == "negative").mean()), 1),
            "neutral_pct": round(float(100.0 * (narr["sentiment"] == "neutral").mean()), 1),
            "positive_pct": round(float(100.0 * (narr["sentiment"] == "positive").mean()), 1),
        },
    }
    with open(os.path.join(OUT_DIR, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    # keep a small classification report table for the readme / notebook
    pd.DataFrame(product["report"]).T.to_csv(os.path.join(OUT_DIR, "product_report.csv"))
    pd.DataFrame(issue["report"]).T.to_csv(os.path.join(OUT_DIR, "issue_report.csv"))
    print("wrote nlp outputs")


if __name__ == "__main__":
    main()
