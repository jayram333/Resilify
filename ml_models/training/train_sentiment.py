import json
import os
import sys
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from ml_models.datasets.generate_sentiment_data import generate_sentiment_dataset
from ml_models.preprocessing.text_cleaner import clean_text

# Completely unseen independent validation test set (not in SENTIMENT_DATA)
INDEPENDENT_SENTIMENT_TEST = [
    ("Feeling genuinely proud after finishing my thesis ahead of the deadline!", "positive"),
    ("Had a wonderful outdoor walk and slept deeply without my smartphone.", "positive"),
    ("So happy that our project demo impressed the external examiners.", "positive"),
    ("Grateful for supportive classmates who helped me prepare today.", "positive"),
    ("Taking offline breaks every hour kept my energy fresh and calm.", "positive"),
    ("I am not happy about wasting four hours scrolling short clips tonight.", "negative"),
    ("I never liked being bombarded with exam anxiety and late notifications.", "negative"),
    ("My concentration is not good at all and I feel completely drained.", "negative"),
    ("I don't want to fall behind again; this burnout feels terrible.", "negative"),
    ("Stressed, exhausted, and miserable after failing my mock assessment.", "negative"),
    ("The examination seating list is posted outside the main auditorium.", "neutral"),
    ("Please submit your lab notebook before 4 PM on Thursday.", "neutral"),
    ("Downloaded the latest dataset CSV into the workspace folder.", "neutral"),
    ("The library closes at 8:30 PM on Saturdays during this semester.", "neutral"),
    ("Recorded two hours of lecture reading on my tablet today.", "neutral"),
]


def train_sentiment_model():
    dataset_path = "ml_models/datasets/sentiment_dataset.csv"
    generate_sentiment_dataset(dataset_path)

    df = pd.read_csv(dataset_path)
    df["cleaned_text"] = df["text"].apply(clean_text)

    # Strictly deduplicate on cleaned text before splitting to guarantee zero leakage
    before = len(df)
    df = df[df["cleaned_text"].str.len() > 0].drop_duplicates(subset=["cleaned_text"]).reset_index(drop=True)
    print(f"Loaded {before} rows; {len(df)} unique cleaned sentiment samples after deduplication.")

    X_train, X_test, y_train, y_test = train_test_split(
        df["cleaned_text"],
        df["label"],
        test_size=0.20,
        random_state=42,
        stratify=df["label"],
    )

    # Preserve negations ("not happy", "never liked", "do not want", "not good") with word + subword TF-IDF
    vectorizer = FeatureUnion([
        ("word", TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=10000,
            sublinear_tf=True,
            min_df=1,
            token_pattern=r"(?u)\b\w+\b",
        )),
        ("char", TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(3, 5),
            max_features=12000,
            sublinear_tf=True,
            min_df=2,
        )),
    ])
    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)

    model = LogisticRegression(max_iter=2000, C=3.0, class_weight="balanced", random_state=42)
    model.fit(X_train_vec, y_train)

    # Cross-validation on training split
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(model, X_train_vec, y_train, cv=cv, scoring="f1_macro")

    # Held-out stratified test evaluation
    y_pred = model.predict(X_test_vec)
    classes = model.classes_.tolist()
    acc = accuracy_score(y_test, y_pred)
    prec, rec, f1, _ = precision_recall_fscore_support(y_test, y_pred, average="macro", zero_division=0)
    report = classification_report(y_test, y_pred, labels=classes, output_dict=True, zero_division=0)
    matrix = confusion_matrix(y_test, y_pred, labels=classes).tolist()

    # Independent unseen validation set evaluation
    ind_texts = [clean_text(t) for t, _ in INDEPENDENT_SENTIMENT_TEST]
    ind_labels = [lbl for _, lbl in INDEPENDENT_SENTIMENT_TEST]
    ind_pred = model.predict(vectorizer.transform(ind_texts))
    ind_acc = accuracy_score(ind_labels, ind_pred)
    ind_report = classification_report(ind_labels, ind_pred, labels=classes, output_dict=True, zero_division=0)
    ind_matrix = confusion_matrix(ind_labels, ind_pred, labels=classes).tolist()

    print(f"Sentiment Held-Out Accuracy: {acc * 100:.2f}% | Macro F1: {f1 * 100:.2f}% | 5-Fold CV F1: {cv_scores.mean() * 100:.2f}%")
    print(f"Sentiment Independent Unseen Set Accuracy: {ind_acc * 100:.2f}%")

    os.makedirs("ml_models/saved_models", exist_ok=True)
    os.makedirs("ml_models/evaluation", exist_ok=True)

    joblib.dump(model, "ml_models/saved_models/sentiment_model.joblib")
    joblib.dump(vectorizer, "ml_models/saved_models/sentiment_vectorizer.joblib")

    metrics = {
        "model_name": "TF-IDF (1-2 ngram, negation-preserving) + LogisticRegression (Sentiment)",
        "unique_samples_total": int(len(df)),
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "cv_5fold_macro_f1_mean": round(float(cv_scores.mean()), 4),
        "accuracy": round(float(acc), 4),
        "macro_precision": round(float(prec), 4),
        "macro_recall": round(float(rec), 4),
        "macro_f1": round(float(f1), 4),
        "classes": classes,
        "classification_report": report,
        "confusion_matrix": matrix,
        "independent_test": {
            "samples": len(INDEPENDENT_SENTIMENT_TEST),
            "accuracy": round(float(ind_acc), 4),
            "classification_report": ind_report,
            "confusion_matrix": ind_matrix,
        },
    }

    with open("ml_models/evaluation/sentiment_metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print("Saved sentiment model, vectorizer, and evaluation metrics.")
    return metrics


if __name__ == "__main__":
    train_sentiment_model()
