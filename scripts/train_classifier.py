"""Optional — trains a supervised classifier so you have accuracy numbers
to put in a report. The Streamlit app does not need this to run.

    python scripts/train_classifier.py

Downloads a labelled resume dataset (the Kaggle CV folder you had has no
labels, so it cannot be trained on — it is test input only).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import joblib
import kagglehub
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

from src.preprocess import clean

OUT = Path(__file__).resolve().parents[1] / "models"


def load() -> pd.DataFrame:
    folder = Path(kagglehub.dataset_download("gauravduttakiit/resume-dataset"))
    csv = next(folder.rglob("*.csv"))
    print(f"loaded {csv.name}")
    df = pd.read_csv(csv)
    df["text"] = df["Resume"].astype(str).map(clean)
    return df[df.text.str.len() > 100]


def main() -> None:
    df = load()
    print(f"{len(df)} resumes, {df.Category.nunique()} categories")

    X_train, X_test, y_train, y_test = train_test_split(
        df.text, df.Category, test_size=0.2, stratify=df.Category, random_state=42
    )

    # ---- baseline: TF-IDF counts words -------------------------------
    tfidf = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=20000,
                        sublinear_tf=True),
        LogisticRegression(max_iter=1000, class_weight="balanced"),
    )
    tfidf.fit(X_train, y_train)
    tfidf_pred = tfidf.predict(X_test)
    print(f"\nTF-IDF accuracy: {accuracy_score(y_test, tfidf_pred):.3f}")

    # ---- pretrained: embeddings understand meaning -------------------
    from src.matcher import get_encoder

    encoder = get_encoder()
    train_vecs = encoder.encode(list(X_train), show_progress_bar=True,
                                normalize_embeddings=True)
    test_vecs = encoder.encode(list(X_test), show_progress_bar=True,
                               normalize_embeddings=True)

    embed_clf = LogisticRegression(max_iter=3000, class_weight="balanced")
    embed_clf.fit(train_vecs, y_train)
    embed_pred = embed_clf.predict(test_vecs)
    print(f"Embedding accuracy: {accuracy_score(y_test, embed_pred):.3f}\n")
    print(classification_report(y_test, embed_pred, zero_division=0))

    OUT.mkdir(exist_ok=True)
    joblib.dump(tfidf, OUT / "tfidf_baseline.joblib")
    joblib.dump(embed_clf, OUT / "embedding_classifier.joblib")
    print(f"saved models to {OUT}")


if __name__ == "__main__":
    main()
