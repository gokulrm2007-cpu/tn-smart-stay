from flask import Blueprint, flash, render_template
from flask_login import current_user

from app.extensions import db
from app.forms.forms import HousePredictionForm, PGRentPredictionForm
from app.models import District, HousePricePrediction, PGRentPrediction
from app.services.ml_service import (
    get_house_metrics,
    get_pg_rent_metrics,
    predict_house_price,
    predict_pg_rent,
)

predictions_bp = Blueprint("predictions", __name__)


@predictions_bp.route("/house-price-prediction", methods=["GET", "POST"])
def house_price_prediction():
    districts = District.query.order_by(District.name.asc()).all()
    form = HousePredictionForm()
    form.district_id.choices = [(d.id, d.name) for d in districts]

    metrics = get_house_metrics()
    result = None

    if form.validate_on_submit():
        district = db.session.get(District, form.district_id.data)
        features = {
            "district": district.name,
            "locality": form.locality.data.strip(),
            "property_type": form.property_type.data,
            "builtup_area": form.builtup_area.data,
            "bedrooms": form.bedrooms.data,
            "bathrooms": form.bathrooms.data,
            "property_age": form.property_age.data,
            "parking": form.parking.data,
            "furnishing": form.furnishing.data,
        }
        try:
            price, model_label, model_metrics = predict_house_price(features, form.model_key.data)
            rec = HousePricePrediction(
                user_id=current_user.id if current_user.is_authenticated else None,
                district_id=district.id,
                locality=features["locality"],
                property_type=features["property_type"],
                builtup_area=features["builtup_area"],
                bedrooms=features["bedrooms"],
                bathrooms=features["bathrooms"],
                property_age=features["property_age"],
                parking=features["parking"],
                furnishing=features["furnishing"],
                model_used=model_label,
                predicted_price=price,
            )
            db.session.add(rec)
            db.session.commit()
            result = {
                "predicted_price": price,
                "price_per_sqft": round(price / max(1, features["builtup_area"])),
                "model_label": model_label,
                "model_metrics": model_metrics,
                "features": features,
            }
        except FileNotFoundError as exc:
            flash(str(exc), "danger")

    history = (
        HousePricePrediction.query.filter_by(user_id=current_user.id)
        .order_by(HousePricePrediction.created_at.desc())
        .limit(8)
        .all()
        if current_user.is_authenticated
        else []
    )

    return render_template(
        "house_prediction.html",
        form=form,
        metrics=metrics,
        result=result,
        history=history,
    )


@predictions_bp.route("/pg-rent-prediction", methods=["GET", "POST"])
def pg_rent_prediction():
    districts = District.query.order_by(District.name.asc()).all()
    form = PGRentPredictionForm()
    form.district_id.choices = [(d.id, d.name) for d in districts]

    metrics = get_pg_rent_metrics()
    result = None

    if form.validate_on_submit():
        district = db.session.get(District, form.district_id.data)
        features = {
            "district": district.name,
            "locality": form.locality.data.strip(),
            "pg_category": form.pg_category.data,
            "room_type": form.room_type.data,
            "sharing_count": form.sharing_count.data,
            "is_ac": form.is_ac.data,
            "food_available": form.food_available.data,
            "attached_bathroom": form.attached_bathroom.data,
            "wifi": form.wifi.data,
            "laundry": form.laundry.data,
            "furnishing": form.furnishing.data,
            "parking": form.parking.data,
            "distance_km": form.distance_km.data,
        }
        try:
            rent, model_label, model_metrics = predict_pg_rent(features, form.model_key.data)
            rec = PGRentPrediction(
                user_id=current_user.id if current_user.is_authenticated else None,
                district_id=district.id,
                locality=features["locality"],
                pg_category=features["pg_category"],
                room_type=features["room_type"],
                sharing_count=features["sharing_count"],
                is_ac=features["is_ac"],
                food_available=features["food_available"],
                attached_bathroom=features["attached_bathroom"],
                wifi=features["wifi"],
                laundry=features["laundry"],
                furnishing=features["furnishing"],
                parking=features["parking"],
                distance_km=features["distance_km"],
                model_used=model_label,
                predicted_rent=rent,
            )
            db.session.add(rec)
            db.session.commit()
            result = {
                "predicted_rent": rent,
                "model_label": model_label,
                "model_metrics": model_metrics,
                "features": features,
            }
        except FileNotFoundError as exc:
            flash(str(exc), "danger")

    history = (
        PGRentPrediction.query.filter_by(user_id=current_user.id)
        .order_by(PGRentPrediction.created_at.desc())
        .limit(8)
        .all()
        if current_user.is_authenticated
        else []
    )

    return render_template(
        "pg_rent_prediction.html",
        form=form,
        metrics=metrics,
        result=result,
        history=history,
    )
