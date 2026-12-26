from flask import Blueprint, jsonify, request
from sqlalchemy import func

from app.extensions import csrf, db
from app.models import Area, Availability, District, PGAccommodation, Room
from app.routes.pg import _apply_pg_filters
from app.services.helpers import format_inr
from app.services.ml_service import predict_house_price, predict_pg_rent

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/districts/<int:district_id>/areas")
def district_areas(district_id):
    areas = Area.query.filter_by(district_id=district_id).order_by(Area.name.asc()).all()
    return jsonify([{"id": a.id, "name": a.name, "pincode": a.pincode or ""} for a in areas])


@api_bp.route("/districts/stats")
def districts_stats():
    districts = District.query.order_by(District.name.asc()).all()
    pg_counts = dict(
        db.session.query(PGAccommodation.district_id, func.count(PGAccommodation.id))
        .filter(PGAccommodation.verification_status != "Inactive")
        .group_by(PGAccommodation.district_id)
        .all()
    )
    bed_counts = dict(
        db.session.query(PGAccommodation.district_id, func.coalesce(func.sum(Availability.available_beds), 0))
        .join(Room, Room.pg_id == PGAccommodation.id)
        .join(Availability, Availability.room_id == Room.id)
        .filter(PGAccommodation.verification_status != "Inactive")
        .group_by(PGAccommodation.district_id)
        .all()
    )
    return jsonify(
        [
            {
                "id": d.id,
                "name": d.name,
                "slug": d.slug,
                "region": d.region,
                "pg_count": pg_counts.get(d.id, 0),
                "available_beds": int(bed_counts.get(d.id, 0)),
            }
            for d in districts
        ]
    )


@api_bp.route("/pgs")
def search_pgs_json():
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 12, type=int), 50)
    forced_cat = request.args.get("forced_category") or None
    query = _apply_pg_filters(PGAccommodation.query, request.args, forced_category=forced_cat)
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    items = []
    for pg in pagination.items:
        items.append(
            {
                "id": pg.id,
                "name": pg.name,
                "slug": pg.slug,
                "category": pg.category,
                "district": pg.district.name,
                "area": pg.area.name,
                "min_rent": pg.min_rent,
                "max_rent": pg.max_rent,
                "available_beds": pg.total_available_beds,
                "food_available": pg.food_available,
                "ac_available": pg.ac_available,
                "is_verified": pg.is_verified,
                "is_sample": pg.is_sample,
                "room_types": pg.available_room_types,
                "primary_image": pg.primary_image_url,
                "rating": pg.average_rating,
                "last_updated": pg.last_availability_update.strftime("%d %b %Y"),
                "url": f"/pg/{pg.slug}",
            }
        )
    return jsonify(
        {
            "total": pagination.total,
            "page": pagination.page,
            "pages": pagination.pages,
            "has_next": pagination.has_next,
            "has_prev": pagination.has_prev,
            "items": items,
        }
    )


@api_bp.route("/pgs/<int:pg_id>/availability")
def pg_availability(pg_id):
    pg = PGAccommodation.query.get_or_404(pg_id)
    return jsonify(
        {
            "pg_id": pg.id,
            "name": pg.name,
            "last_availability_update": pg.last_availability_update.isoformat(),
            "rooms": [
                {
                    "id": r.id,
                    "room_type": r.room_type,
                    "monthly_rent": r.monthly_rent,
                    "is_ac": r.is_ac,
                    "total_beds": r.total_beds,
                    "available_beds": r.available_beds,
                }
                for r in pg.rooms
            ],
        }
    )


@api_bp.route("/predict/house-price", methods=["POST"])
@csrf.exempt
def api_predict_house():
    data = request.get_json(silent=True) or {}
    required = ["district", "locality", "property_type", "builtup_area", "bedrooms", "bathrooms", "property_age", "parking", "furnishing"]
    missing = [k for k in required if k not in data]
    if missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400
    try:
        price, label, m = predict_house_price(data, data.get("model_key", "random_forest"))
        return jsonify(
            {
                "predicted_price": price,
                "formatted_price": format_inr(price),
                "model": label,
                "metrics": m,
                "disclaimer": "Estimate based on synthetic demo training data; not a guaranteed market price.",
            }
        )
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@api_bp.route("/predict/pg-rent", methods=["POST"])
@csrf.exempt
def api_predict_pg_rent():
    data = request.get_json(silent=True) or {}
    required = ["district", "locality", "pg_category", "room_type", "sharing_count", "furnishing"]
    missing = [k for k in required if k not in data]
    if missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400
    data.setdefault("is_ac", False)
    data.setdefault("food_available", True)
    data.setdefault("attached_bathroom", True)
    data.setdefault("wifi", True)
    data.setdefault("laundry", False)
    data.setdefault("parking", False)
    data.setdefault("distance_km", 2.5)
    try:
        rent, label, m = predict_pg_rent(data, data.get("model_key", "random_forest"))
        return jsonify(
            {
                "predicted_rent": rent,
                "formatted_rent": format_inr(rent),
                "model": label,
                "metrics": m,
                "disclaimer": "Estimate based on synthetic demo training data; not guaranteed market rent.",
            }
        )
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500
