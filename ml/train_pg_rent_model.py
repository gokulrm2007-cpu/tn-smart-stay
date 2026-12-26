# -*- coding: utf-8 -*-
"""
PG Monthly Rent Prediction Training Pipeline (Synthetic Development Dataset)
----------------------------------------------------------------------------
NOTE: Generates a clearly labelled synthetic Tamil Nadu PG rent dataset
covering all 38 districts, completely separate from house sale prices.
"""

import json
import os
import sys
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeRegressor

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE_DIR)
from app.services.tn_data import TN_DISTRICTS  # noqa: E402

DATA_DIR = os.path.join(BASE_DIR, "ml", "pg_rent")
MODEL_DIR = os.path.join(BASE_DIR, "ml", "saved_models")
PLOT_DIR = os.path.join(BASE_DIR, "app", "static", "images", "ml")
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(PLOT_DIR, exist_ok=True)


def generate_synthetic_pg_dataset(rows_per_district: int = 110, seed: int = 99) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    categories = ["Men's", "Women's", "Co-Living"]
    cat_mult = {"Men's": 0.96, "Women's": 1.02, "Co-Living": 1.18}
    room_map = [
        ("Single", 1, 1.55),
        ("Double", 2, 1.05),
        ("Triple", 3, 0.78),
        ("Four Sharing", 4, 0.63),
    ]
    furnish_opts = ["Furnished", "Semi-Furnished", "Unfurnished"]
    furnish_add = {"Furnished": 950, "Semi-Furnished": 450, "Unfurnished": 0}

    records = []
    for dist in TN_DISTRICTS:
        base_rent = 7200 * (0.55 + 0.62 * dist["tier"])
        areas = [a[0] for a in dist["areas"]]
        for _ in range(rows_per_district):
            area_idx = int(rng.integers(0, len(areas)))
            locality = areas[area_idx]
            loc_mult = 1.12 - (area_idx * 0.038) + rng.normal(0, 0.025)

            pg_category = str(rng.choice(categories, p=[0.40, 0.36, 0.24]))
            r_idx = int(rng.choice([0, 1, 2, 3], p=[0.20, 0.32, 0.28, 0.20]))
            room_type, sharing_count, room_mult = room_map[r_idx]
            is_ac = int(rng.choice([0, 1], p=[0.52, 0.48]))
            food_available = int(rng.choice([0, 1], p=[0.26, 0.74]))
            attached_bathroom = int(rng.choice([0, 1], p=[0.24, 0.76]))
            wifi = int(rng.choice([0, 1], p=[0.12, 0.88]))
            laundry = int(rng.choice([0, 1], p=[0.40, 0.60]))
            parking = int(rng.choice([0, 1], p=[0.28, 0.72]))
            furnishing = str(rng.choice(furnish_opts, p=[0.55, 0.33, 0.12]))
            distance_km = round(float(np.clip(rng.gamma(2.2, 1.4), 0.3, 18.0)), 1)

            dist_discount = max(0.84, 1.0 - max(0, distance_km - 1.5) * 0.015)
            raw_rent = (
                base_rent * loc_mult * cat_mult[pg_category] * room_mult * dist_discount
                + is_ac * (2100 / (0.65 + 0.35 * sharing_count))
                + food_available * 2400
                + attached_bathroom * 650
                + wifi * 350
                + laundry * 450
                + parking * 250
                + furnish_add[furnishing]
            )
            noise = rng.normal(1.0, 0.045)
            monthly_rent = max(3000, round(raw_rent * noise, -1))

            records.append(
                {
                    "district": dist["name"],
                    "locality": locality,
                    "pg_category": pg_category,
                    "room_type": room_type,
                    "sharing_count": sharing_count,
                    "is_ac": is_ac,
                    "food_available": food_available,
                    "attached_bathroom": attached_bathroom,
                    "wifi": wifi,
                    "laundry": laundry,
                    "furnishing": furnishing,
                    "parking": parking,
                    "distance_km": distance_km,
                    "monthly_rent": monthly_rent,
                    "data_source": "synthetic_demo",
                }
            )

    df = pd.DataFrame(records)
    miss_idx = rng.choice(df.index, size=max(10, int(0.01 * len(df))), replace=False)
    df.loc[miss_idx[: len(miss_idx) // 2], "distance_km"] = np.nan
    df.loc[miss_idx[len(miss_idx) // 2 :], "furnishing"] = np.nan
    return df


def train_and_evaluate():
    print("Generating synthetic Tamil Nadu PG rent dataset...")
    df = generate_synthetic_pg_dataset(rows_per_district=110, seed=99)
    csv_path = os.path.join(DATA_DIR, "tn_pg_rent_synthetic.csv")
    df.to_csv(csv_path, index=False)
    print(f"Saved {len(df)} synthetic records to {csv_path}")

    feature_cols = [
        "district",
        "locality",
        "pg_category",
        "room_type",
        "sharing_count",
        "is_ac",
        "food_available",
        "attached_bathroom",
        "wifi",
        "laundry",
        "furnishing",
        "parking",
        "distance_km",
    ]
    cat_cols = ["district", "locality", "pg_category", "room_type", "furnishing"]
    num_cols = [
        "sharing_count",
        "is_ac",
        "food_available",
        "attached_bathroom",
        "wifi",
        "laundry",
        "parking",
        "distance_km",
    ]

    X = df[feature_cols]
    y = df["monthly_rent"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=99
    )

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "num",
                Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]),
                num_cols,
            ),
            (
                "cat",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
                    ]
                ),
                cat_cols,
            ),
        ]
    )

    estimators = {
        "linear_regression": ("Linear Regression", LinearRegression()),
        "decision_tree": ("Decision Tree Regressor", DecisionTreeRegressor(max_depth=16, min_samples_leaf=4, random_state=99)),
        "random_forest": (
            "Random Forest Regressor",
            RandomForestRegressor(n_estimators=120, max_depth=22, min_samples_leaf=2, random_state=99, n_jobs=-1),
        ),
    }

    metrics = {}
    predictions_store = {}
    for key, (label, est) in estimators.items():
        pipe = Pipeline([("preprocess", preprocessor), ("regressor", est)])
        pipe.fit(X_train, y_train)
        y_pred = pipe.predict(X_test)
        mae = float(mean_absolute_error(y_test, y_pred))
        mse = float(mean_squared_error(y_test, y_pred))
        rmse = float(np.sqrt(mse))
        r2 = float(r2_score(y_test, y_pred))
        metrics[key] = {
            "label": label,
            "mae": round(mae, 2),
            "mse": round(mse, 2),
            "rmse": round(rmse, 2),
            "r2": round(r2, 4),
        }
        predictions_store[key] = y_pred
        out_path = os.path.join(MODEL_DIR, f"pg_rent_{key}.joblib")
        joblib.dump(pipe, out_path, compress=3)
        print(f"  [{label}] MAE=₹{mae:,.0f} | RMSE=₹{rmse:,.0f} | R²={r2:.4f}")

    best_key = max(metrics.keys(), key=lambda k: metrics[k]["r2"])
    summary = {
        "dataset_note": "Synthetic Tamil Nadu PG rent demonstration dataset (not real market data).",
        "total_samples": int(len(df)),
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "best_model": best_key,
        "models": metrics,
    }
    with open(os.path.join(MODEL_DIR, "pg_rent_metrics.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    sns.set_theme(style="whitegrid")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
    names = [metrics[k]["label"].replace(" Regressor", "") for k in metrics]
    r2_vals = [metrics[k]["r2"] for k in metrics]
    rmse_vals = [metrics[k]["rmse"] for k in metrics]
    palette = ["#0f766e", "#10b981", "#0d2b52"]

    bars1 = axes[0].bar(names, r2_vals, color=palette, width=0.58)
    axes[0].set_title("PG Rent Models – R² Score", fontweight="bold", color="#0d2b52")
    axes[0].set_ylim(0, 1.05)
    axes[0].set_ylabel("R² Score")
    for b, v in zip(bars1, r2_vals):
        axes[0].text(b.get_x() + b.get_width() / 2, v + 0.02, f"{v:.3f}", ha="center", fontsize=9, fontweight="bold")

    bars2 = axes[1].bar(names, rmse_vals, color=palette, width=0.58)
    axes[1].set_title("PG Rent Models – RMSE (₹/Month)", fontweight="bold", color="#0d2b52")
    axes[1].set_ylabel("RMSE (₹)")
    for b, v in zip(bars2, rmse_vals):
        axes[1].text(b.get_x() + b.get_width() / 2, v + 25, f"₹{v:,.0f}", ha="center", fontsize=9, fontweight="bold")

    plt.tight_layout()
    plt.savefig(os.path.join(PLOT_DIR, "pg_rent_model_comparison.png"), dpi=140)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.2, 4.4))
    ax.scatter(y_test.values, predictions_store[best_key], alpha=0.35, color="#059669", s=20, edgecolor="none")
    lims = [min(y_test.min(), predictions_store[best_key].min()), max(y_test.max(), predictions_store[best_key].max())]
    ax.plot(lims, lims, "--", color="#0d2b52", linewidth=1.6, label="Ideal Fit")
    ax.set_xlabel("Actual Monthly Rent (₹)")
    ax.set_ylabel("Predicted Monthly Rent (₹)")
    ax.set_title(f"Actual vs Predicted – {metrics[best_key]['label']}", fontweight="bold", color="#0d2b52")
    ax.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(PLOT_DIR, "pg_rent_actual_vs_pred.png"), dpi=140)
    plt.close(fig)
    print("PG rent model training complete!")


if __name__ == "__main__":
    train_and_evaluate()
