"""
Trains the Twitter fake/bot-account model on the real Cresci et al. dataset
(genuine accounts vs. fake followers). Source: harshitkgupta/Fake-Profile-Detection-using-ML

Run with:  python -m app.ml.twitter.train   (from the backend/ folder)
"""

import os
import json
from datetime import datetime, timezone
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score, classification_report, precision_score, recall_score,
    f1_score, roc_auc_score, confusion_matrix,
)
import joblib

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATA_DIR = os.path.join(BASE_DIR, "data", "raw", "twitter")
MODEL_PATH = os.path.join(os.path.dirname(__file__), "model.pkl")
METRICS_PATH = os.path.join(os.path.dirname(__file__), "metrics.json")

FEATURE_COLS = [
    "has_profile_picture",
    "bio_length",
    "account_age_days",
    "follower_count",
    "following_count",
    "posts_per_day",
    "listed_count",
]

# Reference date used to compute account age (matches the "updated" column
# in the source dataset, i.e. when the data was collected).
REFERENCE_DATE = pd.Timestamp("2015-02-14")


def engineer_features(df: pd.DataFrame, is_fake: int) -> pd.DataFrame:
    created = pd.to_datetime(df["created_at"], format="%a %b %d %H:%M:%S %z %Y", errors="coerce", utc=True).dt.tz_localize(None)
    account_age_days = (REFERENCE_DATE - created).dt.days.clip(lower=1).fillna(1)

    bio_length = df["description"].fillna("").astype(str).str.len()
    has_profile_picture = df["default_profile_image"].isna().astype(int)  # NaN = has custom pic
    statuses_count = df["statuses_count"].fillna(0)
    posts_per_day = statuses_count / account_age_days

    return pd.DataFrame({
        "has_profile_picture": has_profile_picture,
        "bio_length": bio_length,
        "account_age_days": account_age_days,
        "follower_count": df["followers_count"].fillna(0),
        "following_count": df["friends_count"].fillna(0),
        "posts_per_day": posts_per_day,
        "listed_count": df["listed_count"].fillna(0),
        "is_fake": is_fake,
    })


def load_dataset():
    genuine = pd.read_csv(os.path.join(DATA_DIR, "users.csv"))
    fake = pd.read_csv(os.path.join(DATA_DIR, "fusers.csv"))

    genuine_features = engineer_features(genuine, is_fake=0)
    fake_features = engineer_features(fake, is_fake=1)

    return pd.concat([genuine_features, fake_features], ignore_index=True)


def train_and_save_model():
    df = load_dataset()
    print(f"Loaded {len(df)} Twitter accounts ({df['is_fake'].sum()} fake, {len(df) - df['is_fake'].sum()} real)")

    X = df[FEATURE_COLS]
    y = df["is_fake"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = RandomForestClassifier(n_estimators=200, max_depth=8, random_state=42, class_weight="balanced")
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]

    print("Accuracy:", accuracy_score(y_test, y_pred))
    print(classification_report(y_test, y_pred))

    joblib.dump(model, MODEL_PATH)
    print(f"Model saved to {MODEL_PATH}")

    metrics = {
        "platform": "twitter",
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_proba)), 4),
        "confusion_matrix": {
            "labels": ["Real (0)", "Fake (1)"],
            "matrix": confusion_matrix(y_test, y_pred).tolist(),
        },
        "feature_importances": {
            name: round(float(imp), 4)
            for name, imp in sorted(
                zip(FEATURE_COLS, model.feature_importances_),
                key=lambda pair: pair[1], reverse=True,
            )
        },
        "train_set_size": int(len(X_train)),
        "test_set_size": int(len(X_test)),
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    with open(METRICS_PATH, "w") as f:
        json.dump(metrics, f, indent=2)
    print(f"Metrics saved to {METRICS_PATH}")


if __name__ == "__main__":
    train_and_save_model()
