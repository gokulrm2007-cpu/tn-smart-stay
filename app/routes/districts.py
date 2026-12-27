from flask import Blueprint, render_template, request
from sqlalchemy import func

from app.extensions import db
from app.models import (
    Area,
    Availability,
    District,
    Facility,
    PGAccommodation,
    Room,
)

districts_bp = Blueprint("districts", __name__)


@districts_bp.route("/districts")
def list_districts():
    region = request.args.get("region", "").strip()
    search = request.args.get("q", "").strip()

    query = District.query
    if region:
        query = query.filter(District.region == region)
    if search:
        query = query.filter(District.name.ilike(f"%{search}%"))

    districts = query.order_by(District.name.asc()).all()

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

    district_cards = [
        {
            "district": d,
            "pg_count": pg_counts.get(d.id, 0),
            "available_beds": int(bed_counts.get(d.id, 0)),
        }
        for d in districts
    ]

    regions = [
        "Northern Tamil Nadu",
        "Western Tamil Nadu",
        "Central Tamil Nadu",
        "Southern Tamil Nadu",
    ]
    return render_template(
        "districts.html",
        district_cards=district_cards,
        regions=regions,
        selected_region=region,
        search=search,
    )


@districts_bp.route("/districts/<slug>")
def district_detail(slug):
    district = District.query.filter_by(slug=slug).first_or_404()
    areas = Area.query.filter_by(district_id=district.id).order_by(Area.name.asc()).all()
    facilities = Facility.query.order_by(Facility.name.asc()).all()

    # Dynamic filters on this district's PGs ONLY
    area_id = request.args.get("area_id", type=int)
    category = request.args.get("category", "").strip()
    room_type = request.args.get("room_type", "").strip()
    min_rent = request.args.get("min_rent", type=int)
    max_rent = request.args.get("max_rent", type=int)
    food = request.args.get("food", "").strip()
    ac = request.args.get("ac", "").strip()
    only_available = request.args.get("available", "").strip()
    only_verified = request.args.get("verified", "").strip()
    sort_by = request.args.get("sort", "newest").strip()
    q = request.args.get("q", "").strip()
    page = request.args.get("page", 1, type=int)

    query = PGAccommodation.query.filter(
        PGAccommodation.district_id == district.id,
        PGAccommodation.verification_status != "Inactive",
    )

    if area_id:
        query = query.filter(PGAccommodation.area_id == area_id)
    if category in ("Men's", "Women's", "Co-Living"):
        query = query.filter(PGAccommodation.category == category)
    if min_rent is not None:
        query = query.filter(PGAccommodation.min_rent >= min_rent)
    if max_rent is not None:
        query = query.filter(PGAccommodation.min_rent <= max_rent)
    if food == "1":
        query = query.filter(PGAccommodation.food_available.is_(True))
    elif food == "0":
        query = query.filter(PGAccommodation.food_available.is_(False))
    if ac == "1":
        query = query.filter(PGAccommodation.ac_available.is_(True))
    elif ac == "0":
        query = query.filter(PGAccommodation.ac_available.is_(False))
    if only_verified == "1":
        query = query.filter(PGAccommodation.verification_status == "Verified")
    if q:
        query = query.join(Area, Area.id == PGAccommodation.area_id).filter(
            db.or_(PGAccommodation.name.ilike(f"%{q}%"), Area.name.ilike(f"%{q}%"))
        )
    if room_type or only_available == "1":
        sub = db.session.query(Room.pg_id).join(Availability, Availability.room_id == Room.id)
        if room_type:
            sub = sub.filter(Room.room_type == room_type)
        if only_available == "1":
            sub = sub.filter(Availability.available_beds > 0)
        query = query.filter(PGAccommodation.id.in_(sub))

    if sort_by == "rent_asc":
        query = query.order_by(PGAccommodation.min_rent.asc())
    elif sort_by == "rent_desc":
        query = query.order_by(PGAccommodation.min_rent.desc())
    else:
        query = query.order_by(PGAccommodation.is_featured.desc(), PGAccommodation.id.desc())

    pagination = query.paginate(page=page, per_page=9, error_out=False)

    # Stats for this district banner
    total_pgs = PGAccommodation.query.filter(
        PGAccommodation.district_id == district.id,
        PGAccommodation.verification_status != "Inactive",
    ).count()
    available_beds = int(
        db.session.query(func.coalesce(func.sum(Availability.available_beds), 0))
        .join(Room, Room.id == Availability.room_id)
        .join(PGAccommodation, PGAccommodation.id == Room.pg_id)
        .filter(
            PGAccommodation.district_id == district.id,
            PGAccommodation.verification_status != "Inactive",
        )
        .scalar()
        or 0
    )
    avg_rent = (
        db.session.query(func.avg(PGAccommodation.min_rent))
        .filter(
            PGAccommodation.district_id == district.id,
            PGAccommodation.verification_status != "Inactive",
        )
        .scalar()
        or 0
    )
    cat_counts = dict(
        db.session.query(PGAccommodation.category, func.count(PGAccommodation.id))
        .filter(
            PGAccommodation.district_id == district.id,
            PGAccommodation.verification_status != "Inactive",
        )
        .group_by(PGAccommodation.category)
        .all()
    )
    area_pg_counts = dict(
        db.session.query(PGAccommodation.area_id, func.count(PGAccommodation.id))
        .filter(
            PGAccommodation.district_id == district.id,
            PGAccommodation.verification_status != "Inactive",
        )
        .group_by(PGAccommodation.area_id)
        .all()
    )
    area_bed_counts = dict(
        db.session.query(PGAccommodation.area_id, func.coalesce(func.sum(Availability.available_beds), 0))
        .join(Room, Room.pg_id == PGAccommodation.id)
        .join(Availability, Availability.room_id == Room.id)
        .filter(
            PGAccommodation.district_id == district.id,
            PGAccommodation.verification_status != "Inactive",
        )
        .group_by(PGAccommodation.area_id)
        .all()
    )
    area_cards = [
        {
            "area": a,
            "pg_count": area_pg_counts.get(a.id, 0),
            "available_beds": int(area_bed_counts.get(a.id, 0)),
        }
        for a in areas
    ]

    return render_template(
        "district_detail.html",
        district=district,
        areas=areas,
        area_cards=area_cards,
        facilities=facilities,
        pgs=pagination.items,
        pagination=pagination,
        stats={
            "total_pgs": total_pgs,
            "available_beds": available_beds,
            "avg_rent": int(round(avg_rent)),
            "mens": cat_counts.get("Men's", 0),
            "womens": cat_counts.get("Women's", 0),
            "coliving": cat_counts.get("Co-Living", 0),
        },
        filters=request.args,
    )
