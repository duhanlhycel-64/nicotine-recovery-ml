import glob
import os
import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    precision_score,
    r2_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler


def load_kaggle_dataset():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_files = glob.glob(os.path.join(base_dir, "data", "*.csv"))
    if not csv_files:
        raise FileNotFoundError("No CSV file found inside server/data/")
    csv_path = csv_files[0]
    print(f"Loading dataset: {os.path.basename(csv_path)}")
    return pd.read_csv(csv_path)


def prepare_features(df: pd.DataFrame):
    data = df.copy()

    def count_triggers(val):
        if pd.isna(val):
            return 0
        s = str(val).strip()
        if not s or s.lower() in {"none", "nan", "no"}:
            return 0
        sep = ";" if ";" in s else ","
        return len([t for t in s.split(sep) if t.strip()])

    data["Trigger_Count"] = data["Craving_Triggers"].apply(count_triggers)

    def scale_to_10(series):
        s = pd.to_numeric(series, errors="coerce").fillna(series.median())
        s_min, s_max = s.min(), s.max()
        if s_max > 10:
            return ((s - s_min) / (s_max - s_min + 1e-9)) * 10.0
        return s

    X = pd.DataFrame({
        "days_smoke_free": pd.to_numeric(data["Day_Number"], errors="coerce").fillna(1).clip(0, 60),
        "cravings": scale_to_10(data["Overall_Craving_Score"]).round(1),
        "anxiety": scale_to_10(data["Daily_Anxiety_Score"]).round(1),
        "mood_score": scale_to_10(data["Mood_Score"]).round(1),
        "sleep_score": scale_to_10(data["Sleep_Quality_Score"]).round(1),
        "trigger_count": data["Trigger_Count"].clip(0, 10),
    })

    # 1. Classification Target (Relapse/Craving Risk: 0=LOW, 1=MODERATE, 2=HIGH)
    resisted = data["Successfully_Resisted"].astype(str).str.strip().str.lower().isin({"yes", "1", "true"})
    peak = scale_to_10(data["Craving_Intensity_Peak"])
    y_class = np.where(
        (~resisted) & (peak >= 5.0), 2,
        np.where((~resisted) | (peak >= 5.5), 1, 0)
    )

    # 2. Regression Target (Next-Day Craving Score per Participant)
    if "Participant_ID" in data.columns:
        data_sorted = data.assign(cravings=X["cravings"]).sort_values(["Participant_ID", "Day_Number"])
        next_craving = data_sorted.groupby("Participant_ID")["cravings"].shift(-1)
        next_craving = next_craving.fillna(data_sorted["cravings"] * 0.92).reindex(data.index)
    else:
        next_craving = X["cravings"].shift(-1).fillna(X["cravings"] * 0.92)

    benchmarks = {
        "total_rows": int(len(data)),
        "total_participants": int(data["Participant_ID"].nunique()) if "Participant_ID" in data.columns else 0,
        "avg_craving_by_day": (
            pd.DataFrame({"day": X["days_smoke_free"].astype(int), "craving": X["cravings"]})
            .groupby("day")["craving"]
            .mean()
            .round(2)
            .to_dict()
        ),
        "overall_resistance_rate": round(float(resisted.mean()) * 100, 1),
    }

    return X, y_class, next_craving.round(2), benchmarks


def train_and_save():
    df = load_kaggle_dataset()
    X, y_class, y_reg, benchmarks = prepare_features(df)
    feature_cols = list(X.columns)

    # --- Model 1: RandomForestClassifier ---
    X_train, X_test, yc_train, yc_test, yr_train, yr_test = train_test_split(
        X, y_class, y_reg, test_size=0.2, random_state=42, stratify=y_class
    )

    clf = RandomForestClassifier(n_estimators=150, max_depth=10, random_state=42, n_jobs=-1)
    clf.fit(X_train, yc_train)
    yc_pred = clf.predict(X_test)

    acc = accuracy_score(yc_test, yc_pred)
    prec = precision_score(yc_test, yc_pred, average="weighted", zero_division=0)
    rec = recall_score(yc_test, yc_pred, average="weighted", zero_division=0)
    f1 = f1_score(yc_test, yc_pred, average="weighted", zero_division=0)
    cm = confusion_matrix(yc_test, yc_pred, labels=[0, 1, 2]).tolist()

    # --- Model 2: RandomForestRegressor (Next-Day Craving Score) ---
    reg = RandomForestRegressor(n_estimators=120, max_depth=10, random_state=42, n_jobs=-1)
    reg.fit(X_train, yr_train)
    yr_pred = reg.predict(X_test)
    reg_mae = mean_absolute_error(yr_test, yr_pred)
    reg_r2 = r2_score(yr_test, yr_pred)

    # --- Model 3: KMeans Clustering (Behavioral Personas) ---
    cluster_cols = ["cravings", "anxiety", "sleep_score", "trigger_count"]
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X[cluster_cols])
    kmeans = KMeans(n_clusters=3, random_state=42, n_init=10)
    kmeans.fit(X_scaled)

    # Label clusters dynamically based on cluster centroid craving + anxiety severity
    centers = scaler.inverse_transform(kmeans.cluster_centers_)
    severity_order = np.argsort(centers[:, 0] + centers[:, 1])  # low -> mid -> high
    persona_templates = [
        {
            "name": "Steady Taperer",
            "summary": "Low baseline craving and balanced anxiety with consistent sleep recovery.",
            "strategy": "Maintain routine check-ins and reinforce trigger-free daily habits.",
        },
        {
            "name": "Stress-Sensitive Quitter",
            "summary": "Moderate urge waves triggered primarily by work/study anxiety spikes.",
            "strategy": "Prioritize 5-minute breathing resets and caffeine reduction during peak work hours.",
        },
        {
            "name": "High-Urge / Sleep-Disrupted",
            "summary": "Elevated craving intensity compounded by restlessness and poor sleep quality.",
            "strategy": "Focus on sleep hygiene, brisk physical movement, and immediate 10-minute urge delays.",
        },
    ]
    cluster_profiles = {}
    for rank, cluster_idx in enumerate(severity_order):
        cluster_profiles[int(cluster_idx)] = persona_templates[rank]

    print(f"Classifier Accuracy: {acc * 100:.2f}% | F1: {f1 * 100:.2f}%")
    print(f"Regressor MAE: {reg_mae:.2f} | R2: {reg_r2:.3f}")

    base_dir = os.path.dirname(os.path.abspath(__file__))
    model_path = os.path.join(base_dir, "craving_model.joblib")

    artifact = {
        "model": clf,
        "regressor": reg,
        "kmeans": kmeans,
        "scaler": scaler,
        "cluster_cols": cluster_cols,
        "cluster_profiles": cluster_profiles,
        "features": feature_cols,
        "labels": {0: "LOW", 1: "MODERATE", 2: "HIGH"},
        "accuracy": round(acc * 100, 2),
        "metrics": {
            "accuracy": round(acc * 100, 1),
            "precision": round(prec * 100, 1),
            "recall": round(rec * 100, 1),
            "f1_score": round(f1 * 100, 1),
            "confusion_matrix": cm,
            "regressor_mae": round(float(reg_mae), 2),
            "regressor_r2": round(float(reg_r2), 3),
        },
        "feature_importances": dict(
            zip(feature_cols, np.round(clf.feature_importances_ * 100, 2))
        ),
        "benchmarks": benchmarks,
    }
    joblib.dump(artifact, model_path)
    print(f"Saved 3-model ML bundle to {model_path}")


if __name__ == "__main__":
    train_and_save()
