from datetime import date
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.forms.forms import AllotmentRequestForm, EnquiryForm, ReviewForm
from app.models import (
    AllotmentRequest,
    Area,
    Availability,
    District,
    Enquiry,
    Facility,
    PGAccommodation,
    Review,
    Room,
    pg_facilities,
)
from app.services.helpers import create_notification, generate_request_code

pg_bp = Blueprint("pg", __name__)


def _apply_pg_filters(query, args, forced_category=None):
    district_id = args.get("district_id", type=int)
    area_id = args.get("area_id", type=int)
    category = forced_category or args.get("category", "").strip()
    room_type = args.get("room_type", "").strip()
    min_rent = args.get("min_rent", type=int)
    max_rent = args.get("max_rent", type=int)
    food = args.get("food", "").strip()
    ac = args.get("ac", "").strip()
    only_available = args.get("available", "").strip()
    only_verified = args.get("verified", "").strip()
    facility_ids = args.getlist("facility_id", type=int)
    q = args.get("q", "").strip()
    sort_by = args.get("sort", "newest").strip()

    query = query.filter(PGAccommodation.verification_status != "Inactive")

    if district_id:
        query = query.filter(PGAccommodation.district_id == district_id)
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
        query = query.join(Area, Area.id == PGAccommodation.area_id).join(
            District, District.id == PGAccommodation.district_id
        ).filter(
            db.or_(
                PGAccommodation.name.ilike(f"%{q}%"),
                Area.name.ilike(f"%{q}%"),
                District.name.ilike(f"%{q}%"),
            )
        )
    if room_type or only_available == "1":
        sub = db.session.query(Room.pg_id).join(Availability, Availability.room_id == Room.id)
        if room_type:
            sub = sub.filter(Room.room_type == room_type)
        if only_available == "1":
            sub = sub.filter(Availability.available_beds > 0)
        query = query.filter(PGAccommodation.id.in_(sub))
    for fid in facility_ids:
        sub_f = db.session.query(pg_facilities.c.pg_id).filter(pg_facilities.c.facility_id == fid)
        query = query.filter(PGAccommodation.id.in_(sub_f))

    if sort_by == "rent_asc":
        query = query.order_by(PGAccommodation.min_rent.asc())
    elif sort_by == "rent_desc":
        query = query.order_by(PGAccommodation.min_rent.desc())
    elif sort_by == "updated":
        query = query.order_by(PGAccommodation.last_availability_update.desc())
    else:
        query = query.order_by(PGAccommodation.is_featured.desc(), PGAccommodation.id.desc())

    return query


def _render_catalog(page_title, page_subtitle, forced_category=None, banner_class="bg-navy-teal"):
    districts = District.query.order_by(District.name.asc()).all()
    selected_district_id = request.args.get("district_id", type=int)
    areas = (
        Area.query.filter_by(district_id=selected_district_id).order_by(Area.name.asc()).all()
        if selected_district_id
        else []
    )
    facilities = Facility.query.order_by(Facility.name.asc()).all()
    page = request.args.get("page", 1, type=int)

    query = _apply_pg_filters(PGAccommodation.query, request.args, forced_category=forced_category)
    pagination = query.paginate(page=page, per_page=12, error_out=False)

    return render_template(
        "pg_list.html",
        page_title=page_title,
        page_subtitle=page_subtitle,
        forced_category=forced_category,
        banner_class=banner_class,
        districts=districts,
        areas=areas,
        facilities=facilities,
        pgs=pagination.items,
        pagination=pagination,
        filters=request.args,
        selected_facility_ids=set(request.args.getlist("facility_id", type=int)),
    )


@pg_bp.route("/pgs")
def find_pg():
    return _render_catalog(
        "Find PG Accommodations",
        "Search across all 38 districts of Tamil Nadu with smart filters for rent, room type, food, AC, and bed availability.",
    )


@pg_bp.route("/mens-pg")
def mens_pg():
    return _render_catalog(
        "Men's PG Accommodations",
        "Curated Men's paying guest stays with Single, Double, Triple, and Four Sharing rooms, mess options, and clear availability updates.",
        forced_category="Men's",
    )


@pg_bp.route("/womens-pg")
def womens_pg():
    return _render_catalog(
        "Women's PG Accommodations",
        "Safe, well-connected Women's PG homes featuring CCTV, gated entry, clean dining, and up-to-date bed availability.",
        forced_category="Women's",
    )


@pg_bp.route("/co-living-pg")
def coliving_pg():
    return _render_catalog(
        "Co-Living PG Accommodations",
        "Modern co-living spaces for professionals and students. Each listing clearly displays the owner's accommodation policy and room restrictions.",
        forced_category="Co-Living",
    )


@pg_bp.route("/pg/<slug>")
def pg_detail(slug):
    pg = PGAccommodation.query.filter_by(slug=slug).first_or_404()

    allotment_form = AllotmentRequestForm()
    allotment_form.room_id.choices = [
        (
            r.id,
            f"{r.room_type} ({'AC' if r.is_ac else 'Non-AC'}) — ₹{r.monthly_rent:,}/mo — {r.available_beds} bed(s) available",
        )
        for r in pg.rooms
    ]
    if not allotment_form.move_in_date.data:
        allotment_form.move_in_date.data = date.today()

    review_form = ReviewForm()
    enquiry_form = EnquiryForm()
    if current_user.is_authenticated:
        enquiry_form.name.data = current_user.full_name
        enquiry_form.email.data = current_user.email
        enquiry_form.phone.data = current_user.phone or ""
    enquiry_form.subject.data = f"Enquiry about {pg.name}"

    similar_pgs = (
        PGAccommodation.query.filter(
            PGAccommodation.district_id == pg.district_id,
            PGAccommodation.id != pg.id,
            PGAccommodation.verification_status != "Inactive",
        )
        .limit(3)
        .all()
    )

    return render_template(
        "pg_detail.html",
        pg=pg,
        allotment_form=allotment_form,
        review_form=review_form,
        enquiry_form=enquiry_form,
        similar_pgs=similar_pgs,
    )


@pg_bp.route("/pg/<slug>/request-allotment", methods=["POST"])
@login_required
def request_allotment(slug):
    pg = PGAccommodation.query.filter_by(slug=slug).first_or_404()
    form = AllotmentRequestForm()
    form.room_id.choices = [(r.id, r.room_type) for r in pg.rooms]

    if not form.validate_on_submit():
        flash("Please review your allotment request details and try again.", "danger")
        return redirect(url_for("pg.pg_detail", slug=slug) + "#allotment-section")

    room = Room.query.filter_by(id=form.room_id.data, pg_id=pg.id).first()
    if not room:
        flash("Selected room type was not found for this PG.", "danger")
        return redirect(url_for("pg.pg_detail", slug=slug))

    if room.available_beds <= 0:
        flash("Sorry, this room type is currently full based on the latest update. Please choose another room.", "warning")
        return redirect(url_for("pg.pg_detail", slug=slug) + "#allotment-section")

    existing = AllotmentRequest.query.filter_by(
        user_id=current_user.id, pg_id=pg.id, room_id=room.id, status="Pending"
    ).first()
    if existing:
        flash(f"You already have a pending request ({existing.request_code}) for this room.", "info")
        return redirect(url_for("auth.profile"))

    req = AllotmentRequest(
        request_code=generate_request_code(),
        user_id=current_user.id,
        pg_id=pg.id,
        room_id=room.id,
        move_in_date=form.move_in_date.data,
        duration_months=form.duration_months.data,
        message=(form.message.data or "").strip(),
        status="Pending",
    )
    db.session.add(req)
    create_notification(
        pg.owner.user_id,
        f"New Allotment Request ({req.request_code})",
        f"{current_user.full_name} requested a {room.room_type} bed at {pg.name}.",
        category="info",
        link="/owner/dashboard",
    )
    create_notification(
        current_user.id,
        f"Allotment Request Submitted ({req.request_code})",
        f"Your request for {pg.name} ({room.room_type}) is Pending review by the PG owner.",
        category="info",
        link="/profile",
    )
    db.session.commit()
    flash(
        f"Allotment request {req.request_code} submitted! Track its status in your profile.",
        "success",
    )
    return redirect(url_for("auth.profile"))


@pg_bp.route("/pg/<slug>/review", methods=["POST"])
@login_required
def add_review(slug):
    pg = PGAccommodation.query.filter_by(slug=slug).first_or_404()
    form = ReviewForm()
    if form.validate_on_submit():
        rev = Review(
            pg_id=pg.id,
            user_id=current_user.id,
            reviewer_name=current_user.full_name,
            rating=form.rating.data,
            comment=form.comment.data.strip(),
            is_sample=False,
        )
        db.session.add(rev)
        db.session.commit()
        flash("Thank you! Your review has been published.", "success")
    else:
        flash("Please provide a rating and a review comment (at least 10 characters).", "danger")
    return redirect(url_for("pg.pg_detail", slug=slug) + "#reviews-section")


@pg_bp.route("/pg/<slug>/enquiry", methods=["POST"])
def send_pg_enquiry(slug):
    pg = PGAccommodation.query.filter_by(slug=slug).first_or_404()
    form = EnquiryForm()
    if form.validate_on_submit():
        enq = Enquiry(
            pg_id=pg.id,
            user_id=current_user.id if current_user.is_authenticated else None,
            name=form.name.data.strip(),
            email=form.email.data.strip().lower(),
            phone=(form.phone.data or "").strip(),
            subject=form.subject.data.strip(),
            message=form.message.data.strip(),
            status="New",
        )
        db.session.add(enq)
        create_notification(
            pg.owner.user_id,
            f"New Enquiry for {pg.name}",
            f"{enq.name} ({enq.email}) sent an enquiry: {enq.subject}",
            category="info",
            link="/owner/dashboard",
        )
        db.session.commit()
        flash("Enquiry sent successfully to the PG owner!", "success")
    else:
        flash("Please fill in all required enquiry fields correctly.", "danger")
    return redirect(url_for("pg.pg_detail", slug=slug) + "#enquiry-section")
