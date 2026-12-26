# -*- coding: utf-8 -*-
"""
House Price Prediction Training Pipeline (Synthetic Development Dataset)
------------------------------------------------------------------------
NOTE: Generates a clearly labelled synthetic Tamil Nadu residential property
dataset covering all 38 districts for development & academic demonstration.
Do NOT present synthetic training data as actual market transaction records.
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

DATA_DIR = os.path.join(BASE_DIR, "ml", "house_price")
MODEL_DIR = os.path.join(BASE_DIR, "ml", "saved_models")
PLOT_DIR = os.path.join(BASE_DIR, "app", "static", "images", "ml")
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(PLOT_DIR, exist_ok=True)


def generate_synthetic_dataset(rows_per_district: int = 110, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    property_types = ["Apartment", "Independent House", "Villa", "Row House", "Residential Plot + Build"]
    type_mult = {
        "Apartment": 1.00,
        "Independent House": 1.12,
        "Villa": 1.38,
        "Row House": 1.08,
        "Residential Plot + Build": 0.96,
    }
    furnish_opts = ["Furnished", "Semi-Furnished", "Unfurnished"]
    furnish_bonus = {"Furnished": 450000, "Semi-Furnished": 200000, "Unfurnished": 0}
    parking_opts = ["Covered", "Open", "None"]
    parking_bonus = {"Covered": 220000, "Open": 90000, "None": 0}

    records = []
    for dist in TN_DISTRICTS:
        base_sqft_rate = 3100 * dist["tier"]
        areas = [a[0] for a in dist["areas"]]
        for i in range(rows_per_district):
            area_idx = int(rng.integers(0, len(areas)))
            locality = areas[area_idx]
            # First listed area gets a slight prime-locality multiplier
            loc_mult = 1.14 - (area_idx * 0.045) + rng.normal(0, 0.03)
            prop_type = str(rng.choice(property_types, p=[0.40, 0.30, 0.12, 0.10, 0.08]))
            bedrooms = int(rng.choice([1, 2, 3, 4, 5], p=[0.08, 0.36, 0.36, 0.15, 0.05]))
            bathrooms = max(1, min(bedrooms + 1, bedrooms + int(rng.choice([-1, 0, 1], p=[0.18, 0.62, 0.20]))))
            builtup_area = int(
                np.clip(bedrooms * 480 + rng.normal(240, 190), 420, 5200)
            )
            if prop_type == "Villa":
                builtup_area = int(min(5800, builtup_area * 1.25))
            age = int(rng.integers(0, 32))
            parking = str(rng.choice(parking_opts, p=[0.52, 0.30, 0.18]))
            furnishing = str(rng.choice(furnish_opts, p=[0.28, 0.44, 0.28]))

            age_factor = max(0.68, 1.0 - age * 0.011)
            raw_price = (
                builtup_area * base_sqft_rate * loc_mult * type_mult[prop_type] * age_factor
                + bathrooms * 120000
                + bedrooms * 180000
                + furnish_bonus[furnishing]
                + parking_bonus[parking]
            )
            noise = rng.normal(1.0, 0.055)
            price = max(850000, round(raw_price * noise, -3))

            records.append(
                {
                    "district": dist["name"],
                    "locality": locality,
                    "property_type": prop_type,
                    "builtup_area": builtup_area,
                    "bedrooms": bedrooms,
                    "bathrooms": bathrooms,
                    "property_age": age,
                    "parking": parking,
                    "furnishing": furnishing,
                    "price_inr": price,
                    "data_source": "synthetic_demo",
                }
            )

    df = pd.DataFrame(records)
    # Inject a tiny realistic missing rate so preprocessing handles imputation
    miss_idx = rng.choice(df.index, size=max(10, int(0.01 * len(df))), replace=False)
    df.loc[miss_idx[: len(miss_idx) // 2], "property_age"] = np.nan
    df.loc[miss_idx[len(miss_idx) // 2 :], "furnishing"] = np.nan
    return df


def train_and_evaluate():
    print("Generating synthetic Tamil Nadu house price dataset...")
    df = generate_synthetic_dataset(rows_per_district=110, seed=42)
    csv_path = os.path.join(DATA_DIR, "tn_house_prices_synthetic.csv")
    df.to_csv(csv_path, index=False)
    print(f"Saved {len(df)} synthetic records to {csv_path}")

    feature_cols = [
        "district",
        "locality",
        "property_type",
        "builtup_area",
        "bedrooms",
        "bathrooms",
        "property_age",
        "parking",
        "furnishing",
    ]
    cat_cols = ["district", "locality", "property_type", "parking", "furnishing"]
    num_cols = ["builtup_area", "bedrooms", "bathrooms", "property_age"]

    X = df[feature_cols]
    y = df["price_inr"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42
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
        "decision_tree": ("Decision Tree Regressor", DecisionTreeRegressor(max_depth=16, min_samples_leaf=4, random_state=42)),
        "random_forest": (
            "Random Forest Regressor",
            RandomForestRegressor(n_estimators=120, max_depth=22, min_samples_leaf=2, random_state=42, n_jobs=-1),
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
        out_path = os.path.join(MODEL_DIR, f"house_price_{key}.joblib")
        joblib.dump(pipe, out_path, compress=3)
        print(f"  [{label}] MAE=₹{mae:,.0f} | RMSE=₹{rmse:,.0f} | R²={r2:.4f}")

    best_key = max(metrics.keys(), key=lambda k: metrics[k]["r2"])
    summary = {
        "dataset_note": "Synthetic Tamil Nadu demonstration dataset (not real market transactions).",
        "total_samples": int(len(df)),
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "best_model": best_key,
        "models": metrics,
    }
    with open(os.path.join(MODEL_DIR, "house_metrics.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    # Evaluation charts
    sns.set_theme(style="whitegrid")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
    names = [metrics[k]["label"].replace(" Regressor", "") for k in metrics]
    r2_vals = [metrics[k]["r2"] for k in metrics]
    rmse_lakhs = [metrics[k]["rmse"] / 100000 for k in metrics]
    palette = ["#0f4c5c", "#2a9d8f", "#0d2b52"]

    bars1 = axes[0].bar(names, r2_vals, color=palette, width=0.58)
    axes[0].set_title("House Price Models – R² Score", fontweight="bold", color="#0d2b52")
    axes[0].set_ylim(0, 1.05)
    axes[0].set_ylabel("R² Score")
    for b, v in zip(bars1, r2_vals):
        axes[0].text(b.get_x() + b.get_width() / 2, v + 0.02, f"{v:.3f}", ha="center", fontsize=9, fontweight="bold")

    bars2 = axes[1].bar(names, rmse_lakhs, color=palette, width=0.58)
    axes[1].set_title("House Price Models – RMSE (₹ Lakhs)", fontweight="bold", color="#0d2b52")
    axes[1].set_ylabel("RMSE (₹ Lakhs)")
    for b, v in zip(bars2, rmse_lakhs):
        axes[1].text(b.get_x() + b.get_width() / 2, v + 0.15, f"₹{v:.1f}L", ha="center", fontsize=9, fontweight="bold")

    plt.tight_layout()
    plt.savefig(os.path.join(PLOT_DIR, "house_model_comparison.png"), dpi=140)
    plt.close(fig)

    # Actual vs Predicted scatter for best model
    fig, ax = plt.subplots(figsize=(6.2, 4.4))
    y_t_l = y_test.values / 100000
    y_p_l = predictions_store[best_key] / 100000
    ax.scatter(y_t_l, y_p_l, alpha=0.35, color="#0f766e", s=20, edgecolor="none")
    lims = [min(y_t_l.min(), y_p_l.min()), max(y_t_l.max(), y_p_l.max())]
    ax.plot(lims, lims, "--", color="#0d2b52", linewidth=1.6, label="Ideal Fit")
    ax.set_xlabel("Actual Price (₹ Lakhs)")
    ax.set_ylabel("Predicted Price (₹ Lakhs)")
    ax.set_title(f"Actual vs Predicted – {metrics[best_key]['label']}", fontweight="bold", color="#0d2b52")
    ax.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(PLOT_DIR, "house_actual_vs_pred.png"), dpi=140)
    plt.close(fig)
    print("House price model training complete!")


if __name__ == "__main__":
    train_and_evaluate()
