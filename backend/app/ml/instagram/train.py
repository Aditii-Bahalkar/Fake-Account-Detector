"""
Trains the Instagram fake-account model on the real InstaFake Dataset
(Akyon & Kalfaoglu, 2019). Source: github.com/fcakyon/instafake-dataset

Run with:  python -m app.ml.instagram.train   (from the backend/ folder)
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
DATA_DIR = os.path.join(BASE_DIR, "data", "raw", "instagram")
MODEL_PATH = os.path.join(os.path.dirname(__file__), "model.pkl")
METRICS_PATH = os.path.join(os.path.dirname(__file__), "metrics.json")

FEATURE_COLS = [
    "user_has_profile_pic",
    "user_is_private",
    "username_length",
    "username_digit_count",
    "user_biography_length",
    "user_media_count",
    "user_follower_count",
    "user_following_count",
]


def load_dataset():
    with open(os.path.join(DATA_DIR, "fakeAccountData.json")) as f:
        fake_raw = json.load(f)
    with open(os.path.join(DATA_DIR, "realAccountData.json")) as f:
        real_raw = json.load(f)

    records = []
    for row in fake_raw + real_raw:
        records.append({
            "user_has_profile_pic": row.get("userHasProfilPic", 0),
            "user_is_private": row.get("userIsPrivate", 0),
            "username_length": row.get("usernameLength", 0),
            "username_digit_count": row.get("usernameDigitCount", 0),
            "user_biography_length": row.get("userBiographyLength", 0),
            "user_media_count": row.get("userMediaCount", 0),
            "user_follower_count": row.get("userFollowerCount", 0),
            "user_following_count": row.get("userFollowingCount", 0),
            "is_fake": row.get("isFake", 0),
        })

    return pd.DataFrame(records)


def train_and_save_model():
    df = load_dataset()
    print(f"Loaded {len(df)} Instagram accounts ({df['is_fake'].sum()} fake, {len(df) - df['is_fake'].sum()} real)")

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
        "platform": "instagram",
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_proba)), 4),
        "confusion_matrix": {
            "labels": ["Real (0)", "Fake (1)"],
            # rows = actual, cols = predicted -> [[TN, FP], [FN, TP]]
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
