import json
import os
import joblib
import pandas as pd
from flask import current_app

_CACHE = {
    "house": {},
    "pg": {},
}

MODEL_KEYS = {
    "random_forest": "Random Forest Regressor",
    "decision_tree": "Decision Tree Regressor",
    "linear_regression": "Linear Regression",
}


def _models_dir() -> str:
    return current_app.config["SAVED_MODELS_DIR"]


def get_house_metrics() -> dict:
    path = os.path.join(_models_dir(), "house_metrics.json")
    if not os.path.exists(path):
        return {"available": False, "models": {}, "best_model": "random_forest"}
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    data["available"] = True
    return data


def get_pg_rent_metrics() -> dict:
    path = os.path.join(_models_dir(), "pg_rent_metrics.json")
    if not os.path.exists(path):
        return {"available": False, "models": {}, "best_model": "random_forest"}
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    data["available"] = True
    return data


def _load_model(group: str, model_key: str):
    if model_key not in MODEL_KEYS:
        model_key = "random_forest"
    if model_key in _CACHE[group]:
        return _CACHE[group][model_key]

    prefix = "house_price" if group == "house" else "pg_rent"
    path = os.path.join(_models_dir(), f"{prefix}_{model_key}.joblib")
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Trained model file not found ({path}). Run ml/train_{'house' if group == 'house' else 'pg_rent'}_model.py first."
        )
    model = joblib.load(path)
    _CACHE[group][model_key] = model
    return model


def predict_house_price(features: dict, model_key: str = "random_forest") -> tuple[float, str, dict]:
    if model_key not in MODEL_KEYS:
        model_key = "random_forest"
    model = _load_model("house", model_key)
    df = pd.DataFrame(
        [
            {
                "district": features["district"],
                "locality": features["locality"],
                "property_type": features["property_type"],
                "builtup_area": int(features["builtup_area"]),
                "bedrooms": int(features["bedrooms"]),
                "bathrooms": int(features["bathrooms"]),
                "property_age": int(features["property_age"]),
                "parking": features["parking"],
                "furnishing": features["furnishing"],
            }
        ]
    )
    pred = float(model.predict(df)[0])
    pred = max(500000.0, round(pred, 2))
    metrics = get_house_metrics()
    model_metrics = metrics.get("models", {}).get(model_key, {})
    return pred, MODEL_KEYS[model_key], model_metrics


def predict_pg_rent(features: dict, model_key: str = "random_forest") -> tuple[float, str, dict]:
    if model_key not in MODEL_KEYS:
        model_key = "random_forest"
    model = _load_model("pg", model_key)
    df = pd.DataFrame(
        [
            {
                "district": features["district"],
                "locality": features["locality"],
                "pg_category": features["pg_category"],
                "room_type": features["room_type"],
                "sharing_count": int(features["sharing_count"]),
                "is_ac": int(bool(features["is_ac"])),
                "food_available": int(bool(features["food_available"])),
                "attached_bathroom": int(bool(features["attached_bathroom"])),
                "wifi": int(bool(features["wifi"])),
                "laundry": int(bool(features["laundry"])),
                "furnishing": features["furnishing"],
                "parking": int(bool(features["parking"])),
                "distance_km": float(features["distance_km"]),
            }
        ]
    )
    pred = float(model.predict(df)[0])
    pred = max(2500.0, round(pred, -1))  # round to nearest ₹10
    metrics = get_pg_rent_metrics()
    model_metrics = metrics.get("models", {}).get(model_key, {})
    return pred, MODEL_KEYS[model_key], model_metrics
