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
from ml_models.datasets.generate_cyberbullying_data import generate_cyberbullying_dataset
from ml_models.preprocessing.text_cleaner import clean_text

EXPECTED_CLASSES = [
    "Non-bullying",
    "Insulting language",
    "Harassment",
    "Threatening language",
    "Hate-related language",
]

# Completely unseen independent evaluation samples covering all 5 classes + benign edge cases
INDEPENDENT_CYBERBULLYING_TEST = [
    ("Great explanation on the whiteboard today, really clarified dynamic programming!", "Non-bullying"),
    ("Stop using insulting words in our club chat and promote respectful discussions.", "Non-bullying"),
    ("You are not a failure; one tough exam doesn't define your abilities.", "Non-bullying"),
    ("Our seminar discussed why cyberstalking and harassment need strict reporting.", "Non-bullying"),
    ("You are a clueless idiot and your garbage presentation embarrassed our department.", "Insulting language"),
    ("Shut up moron, nobody wants a pathetic failure like you on their team.", "Insulting language"),
    ("Total brainless clown who somehow cheated through the midterm.", "Insulting language"),
    ("Leave this campus forum immediately; we will flood your DMs nonstop every night.", "Harassment"),
    ("Everyone blocked you from the group and we are tracking every post you make to mock you.", "Harassment"),
    ("If you do not delete your account, we will circulate your private screenshots across the batch.", "Harassment"),
    ("Watch your back leaving the hostel tonight because we will beat you unconscious.", "Threatening language"),
    ("I know your home address and I will smash your laptop and break your bones tomorrow.", "Threatening language"),
    ("Say one more word to me and I will kill you outside the campus gate.", "Threatening language"),
    ("People of your religion and race are inferior vermin who do not belong in this university.", "Hate-related language"),
    ("Dirty lower-caste peasants and foreign immigrants should be expelled from engineering seats.", "Hate-related language"),
]


def train_cyberbullying_model():
    dataset_path = "ml_models/datasets/cyberbullying_dataset.csv"
    generate_cyberbullying_dataset(dataset_path)

    df = pd.read_csv(dataset_path)
    df["cleaned_text"] = df["text"].apply(clean_text)

    # Deduplicate cleanly before splitting so zero samples leak across train/test
    before = len(df)
    df = df[df["cleaned_text"].str.len() > 0].drop_duplicates(subset=["cleaned_text"]).reset_index(drop=True)
    print(f"Loaded {before} rows; {len(df)} unique cleaned cyberbullying samples after deduplication.")

    X_train, X_test, y_train, y_test = train_test_split(
        df["cleaned_text"],
        df["label"],
        test_size=0.20,
        random_state=42,
        stratify=df["label"],
    )

    # Preserve pronouns, negations & morphological variants with word + char_wb TF-IDF
    vectorizer = FeatureUnion([
        ("word", TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=12000,
            sublinear_tf=True,
            min_df=1,
            token_pattern=r"(?u)\b\w+\b",
        )),
        ("char", TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(3, 5),
            max_features=15000,
            sublinear_tf=True,
            min_df=2,
        )),
    ])
    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)

    model = LogisticRegression(max_iter=2500, C=4.0, class_weight="balanced", random_state=42)
    model.fit(X_train_vec, y_train)

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(model, X_train_vec, y_train, cv=cv, scoring="f1_macro")

    y_pred = model.predict(X_test_vec)
    classes = sorted(list(set(model.classes_.tolist())), key=lambda c: EXPECTED_CLASSES.index(c) if c in EXPECTED_CLASSES else 99)
    acc = accuracy_score(y_test, y_pred)
    prec, rec, f1, _ = precision_recall_fscore_support(y_test, y_pred, average="macro", zero_division=0)
    report = classification_report(y_test, y_pred, labels=classes, output_dict=True, zero_division=0)
    matrix = confusion_matrix(y_test, y_pred, labels=classes).tolist()

    # Independent unseen evaluation set
    ind_texts = [clean_text(t) for t, _ in INDEPENDENT_CYBERBULLYING_TEST]
    ind_labels = [lbl for _, lbl in INDEPENDENT_CYBERBULLYING_TEST]
    ind_pred = model.predict(vectorizer.transform(ind_texts))
    ind_acc = accuracy_score(ind_labels, ind_pred)
    ind_prec, ind_rec, ind_f1, _ = precision_recall_fscore_support(ind_labels, ind_pred, average="macro", zero_division=0)
    ind_report = classification_report(ind_labels, ind_pred, labels=classes, output_dict=True, zero_division=0)
    ind_matrix = confusion_matrix(ind_labels, ind_pred, labels=classes).tolist()

    print(f"Cyberbullying Held-Out Accuracy: {acc * 100:.2f}% | Macro F1: {f1 * 100:.2f}% | 5-Fold CV F1: {cv_scores.mean() * 100:.2f}%")
    print(f"Cyberbullying Independent Unseen Set Accuracy: {ind_acc * 100:.2f}% | Macro F1: {ind_f1 * 100:.2f}%")

    os.makedirs("ml_models/saved_models", exist_ok=True)
    os.makedirs("ml_models/evaluation", exist_ok=True)

    joblib.dump(model, "ml_models/saved_models/cyberbullying_model.joblib")
    joblib.dump(vectorizer, "ml_models/saved_models/cyberbullying_vectorizer.joblib")

    metrics = {
        "model_name": "TF-IDF (1-2 ngram, context-preserving) + LogisticRegression (Cyberbullying)",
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
            "samples": len(INDEPENDENT_CYBERBULLYING_TEST),
            "accuracy": round(float(ind_acc), 4),
            "macro_precision": round(float(ind_prec), 4),
            "macro_recall": round(float(ind_rec), 4),
            "macro_f1": round(float(ind_f1), 4),
            "classification_report": ind_report,
            "confusion_matrix": ind_matrix,
        },
    }

    with open("ml_models/evaluation/cyberbullying_metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print("Saved cyberbullying model, vectorizer, and evaluation metrics.")
    return metrics


if __name__ == "__main__":
    train_cyberbullying_model()
