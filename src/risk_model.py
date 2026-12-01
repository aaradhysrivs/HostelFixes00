"""XGBoost Repeat-Complaint Risk Predictor and Pre-Closure Gatekeeper."""

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from xgboost import XGBClassifier

CLUSTERED_DATA_PATH = "data/clustered_grievances.csv"
MODEL_OUTPUT_PATH = "models/risk_model.joblib"
PATCH_KEYWORDS = ("reset", "restarted", "flushed", "briefly", "temporary", "patch")


def extract_features(df: pd.DataFrame) -> pd.DataFrame:
    """Engineer operational and false-fix signals for repeat prediction."""
    feat = pd.DataFrame()
    feat["block"] = df["block"]
    feat["floor"] = df["floor"]
    feat["category"] = df["category"]
    feat["resolution_mins"] = df["resolution_mins"]
    feat["hour"] = pd.to_datetime(df["timestamp"]).dt.hour

    # Detect temporary "patch" resolution notes
    notes = df["resolution_note"].fillna("").str.lower()
    feat["is_patch_note"] = notes.apply(
        lambda x: 1 if any(k in x for k in PATCH_KEYWORDS) else 0
    )
    return feat


def train_risk_model() -> None:
    """Train XGBoost pipeline, evaluate PR-AUC/ROC-AUC, and save model."""
    df = pd.read_csv(CLUSTERED_DATA_PATH)
    X = extract_features(df)
    y = df["reopened_within_14d"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), ["block", "category"]),
            ("num", "passthrough", ["floor", "resolution_mins", "hour", "is_patch_note"]),
        ]
    )

    pipeline = Pipeline(
        steps=[
            ("prep", preprocessor),
            (
                "clf",
                XGBClassifier(
                    n_estimators=100,
                    max_depth=4,
                    learning_rate=0.1,
                    random_state=42,
                    eval_metric="logloss",
                ),
            ),
        ]
    )

    pipeline.fit(X_train, y_train)
    probs = pipeline.predict_proba(X_test)[:, 1]

    pr_auc = average_precision_score(y_test, probs)
    roc_auc = roc_auc_score(y_test, probs)

    joblib.dump(pipeline, MODEL_OUTPUT_PATH)
    print(f"Risk model trained and saved to {MODEL_OUTPUT_PATH}")
    print(f"Evaluation -> PR-AUC: {pr_auc:.3f} | ROC-AUC: {roc_auc:.3f}")


def predict_repeat_risk(
    block: str,
    floor: int,
    category: str,
    resolution_mins: int,
    resolution_note: str,
    hour: int = 18,
    model_path: str = MODEL_OUTPUT_PATH,
) -> float:
    """Predict probability (0.0 to 1.0) that a ticket will repeat within 14 days."""
    model = joblib.load(model_path)
    is_patch = 1 if any(k in resolution_note.lower() for k in PATCH_KEYWORDS) else 0
    row = pd.DataFrame(
        [
            {
                "block": block,
                "floor": floor,
                "category": category,
                "resolution_mins": resolution_mins,
                "hour": hour,
                "is_patch_note": is_patch,
            }
        ]
    )
    return float(model.predict_proba(row)[0, 1])


if __name__ == "__main__":
    train_risk_model()