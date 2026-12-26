import os
from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    send_from_directory,
    url_for,
)
from flask_login import current_user
from sqlalchemy import func

from app.extensions import db
from app.forms.forms import EnquiryForm
from app.models import (
    Availability,
    District,
    Enquiry,
    Facility,
    PGAccommodation,
    Review,
    Room,
)

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def home():
    districts = District.query.order_by(District.name.asc()).all()

    # Aggregate PG counts and available beds per district in one efficient pass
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

    popular_pgs = (
        PGAccommodation.query.filter_by(is_featured=True)
        .filter(PGAccommodation.verification_status != "Inactive")
        .limit(6)
        .all()
    )
    recent_pgs = (
        PGAccommodation.query.filter(PGAccommodation.verification_status != "Inactive")
        .order_by(PGAccommodation.created_at.desc(), PGAccommodation.id.desc())
        .limit(6)
        .all()
    )
    mens_pgs = (
        PGAccommodation.query.filter_by(category="Men's")
        .filter(PGAccommodation.verification_status != "Inactive")
        .order_by(PGAccommodation.is_featured.desc(), PGAccommodation.min_rent.asc())
        .limit(4)
        .all()
    )
    womens_pgs = (
        PGAccommodation.query.filter_by(category="Women's")
        .filter(PGAccommodation.verification_status != "Inactive")
        .order_by(PGAccommodation.is_featured.desc(), PGAccommodation.min_rent.asc())
        .limit(4)
        .all()
    )
    coliving_pgs = (
        PGAccommodation.query.filter_by(category="Co-Living")
        .filter(PGAccommodation.verification_status != "Inactive")
        .order_by(PGAccommodation.is_featured.desc(), PGAccommodation.min_rent.asc())
        .limit(4)
        .all()
    )
    recommended_rooms = (
        Room.query.join(PGAccommodation)
        .join(Availability, Availability.room_id == Room.id)
        .filter(PGAccommodation.verification_status == "Verified", Availability.available_beds > 0)
        .order_by(Room.monthly_rent.asc())
        .limit(6)
        .all()
    )

    facilities = Facility.query.order_by(Facility.name.asc()).limit(12).all()
    sample_reviews = (
        Review.query.filter_by(is_sample=True)
        .order_by(Review.rating.desc(), Review.id.desc())
        .limit(3)
        .all()
    )

    total_pgs = PGAccommodation.query.filter(PGAccommodation.verification_status != "Inactive").count()
    total_beds = int(db.session.query(func.coalesce(func.sum(Availability.available_beds), 0)).scalar() or 0)
    verified_pgs = PGAccommodation.query.filter_by(verification_status="Verified").count()

    stats = {
        "districts": len(districts),
        "total_pgs": total_pgs,
        "available_beds": total_beds,
        "verified_pgs": verified_pgs,
    }

    return render_template(
        "home.html",
        district_cards=district_cards,
        popular_pgs=popular_pgs,
        recent_pgs=recent_pgs,
        mens_pgs=mens_pgs,
        womens_pgs=womens_pgs,
        coliving_pgs=coliving_pgs,
        recommended_rooms=recommended_rooms,
        facilities=facilities,
        sample_reviews=sample_reviews,
        stats=stats,
    )


@main_bp.route("/about")
def about():
    stats = {
        "districts": District.query.count(),
        "pgs": PGAccommodation.query.filter(PGAccommodation.verification_status != "Inactive").count(),
        "beds": int(db.session.query(func.coalesce(func.sum(Availability.available_beds), 0)).scalar() or 0),
    }
    return render_template("about.html", stats=stats)


@main_bp.route("/contact", methods=["GET", "POST"])
def contact():
    form = EnquiryForm()
    if current_user.is_authenticated and not form.is_submitted():
        form.name.data = current_user.full_name
        form.email.data = current_user.email
        form.phone.data = current_user.phone or ""

    if form.validate_on_submit():
        enq = Enquiry(
            user_id=current_user.id if current_user.is_authenticated else None,
            name=form.name.data.strip(),
            email=form.email.data.strip().lower(),
            phone=(form.phone.data or "").strip(),
            subject=form.subject.data.strip(),
            message=form.message.data.strip(),
            status="New",
        )
        db.session.add(enq)
        db.session.commit()
        flash("Thank you! Your enquiry has been saved. Our support team will review it shortly.", "success")
        return redirect(url_for("main.contact"))

    return render_template("contact.html", form=form)


@main_bp.route("/uploads/<path:filename>")
def uploaded_file(filename):
    """Serve owner-uploaded PG and district images safely from UPLOAD_FOLDER."""
    upload_root = current_app.config["UPLOAD_FOLDER"]
    # Prevent directory traversal; send_from_directory already enforces this
    safe_root = os.path.abspath(upload_root)
    return send_from_directory(safe_root, filename)
