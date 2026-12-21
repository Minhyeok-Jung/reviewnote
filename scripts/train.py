"""Train the Korean movie review sentiment model.

Data: NSMC (Naver Sentiment Movie Corpus, https://github.com/e9t/nsmc)
Model: character n-gram TF-IDF + Logistic Regression (scikit-learn)
Output: models/sentiment.joblib, models/metrics.json
"""
from __future__ import annotations

import argparse
import csv
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
MODEL_DIR = ROOT / "models"
BASE_URL = "https://raw.githubusercontent.com/e9t/nsmc/master/"


def download(name: str) -> Path:
    DATA_DIR.mkdir(exist_ok=True)
    path = DATA_DIR / name
    if not path.exists():
        print(f"[download] {name}")
        tmp = path.with_suffix(".part")
        urllib.request.urlretrieve(BASE_URL + name, tmp)
        tmp.replace(path)
    return path


def load(path: Path, limit: int | None):
    texts, labels = [], []
    with path.open(encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        for row in reader:
            doc = (row["document"] or "").strip()
            if not doc:
                continue
            texts.append(doc)
            labels.append(int(row["label"]))
            if limit and len(texts) >= limit:
                break
    return texts, labels


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=None,
                        help="use only the first N training rows (quick test)")
    args = parser.parse_args()

    x_train, y_train = load(download("ratings_train.txt"), args.limit)
    x_test, y_test = load(download("ratings_test.txt"), args.limit and max(args.limit // 3, 1))
    print(f"train={len(x_train):,}  test={len(x_test):,}")

    model = Pipeline([
        ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(1, 3),
                                  min_df=2, sublinear_tf=True, max_features=300_000)),
        ("clf", LogisticRegression(max_iter=1000)),
    ])
    start = time.time()
    model.fit(x_train, y_train)
    elapsed = time.time() - start

    pred = model.predict(x_test)
    metrics = {
        "accuracy": round(accuracy_score(y_test, pred), 4),
        "f1": round(f1_score(y_test, pred), 4),
        "train_size": len(x_train),
        "test_size": len(x_test),
        "train_seconds": round(elapsed, 1),
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "dataset": "NSMC (Naver Sentiment Movie Corpus)",
        "algorithm": "char n-gram TF-IDF + Logistic Regression",
    }
    MODEL_DIR.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_DIR / "sentiment.joblib", compress=3)
    (MODEL_DIR / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    print(f"saved -> {MODEL_DIR / 'sentiment.joblib'}")


if __name__ == "__main__":
    main()
