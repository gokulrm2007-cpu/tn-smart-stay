from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import func

from app.extensions import db
from app.forms.forms import AreaAdminForm, FacilityAdminForm
from app.models import (
    AllotmentRequest,
    Area,
    Availability,
    District,
    Enquiry,
    Facility,
    HousePricePrediction,
    PGAccommodation,
    PGImage,
    PGOwner,
    PGRentPrediction,
    Review,
    Role,
    Room,
    User,
)
from app.services.helpers import (
    create_notification,
    process_allotment_decision,
    role_required,
    save_uploaded_image,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard")
@role_required("admin")
def dashboard():
    total_users = User.query.join(Role).filter(Role.name == "user").count()
    total_owners = PGOwner.query.count()
    total_pgs = PGAccommodation.query.count()
    pending_pgs = PGAccommodation.query.filter_by(verification_status="Pending Verification").count()
    verified_pgs = PGAccommodation.query.filter_by(verification_status="Verified").count()
    available_beds = int(db.session.query(func.coalesce(func.sum(Availability.available_beds), 0)).scalar() or 0)
    pending_requests = AllotmentRequest.query.filter_by(status="Pending").count()

    mens_count = PGAccommodation.query.filter_by(category="Men's").count()
    womens_count = PGAccommodation.query.filter_by(category="Women's").count()
    coliving_count = PGAccommodation.query.filter_by(category="Co-Living").count()

    district_pg_stats = (
        db.session.query(District.name, func.count(PGAccommodation.id).label("cnt"))
        .outerjoin(PGAccommodation, PGAccommodation.district_id == District.id)
        .group_by(District.id, District.name)
        .order_by(District.name.asc())
        .all()
    )

    recent_users = User.query.order_by(User.created_at.desc()).limit(6).all()
    recent_pgs = PGAccommodation.query.order_by(PGAccommodation.created_at.desc()).limit(8).all()
    pending_pg_list = (
        PGAccommodation.query.filter_by(verification_status="Pending Verification")
        .order_by(PGAccommodation.created_at.desc())
        .limit(10)
        .all()
    )
    allotment_list = (
        AllotmentRequest.query.order_by(AllotmentRequest.created_at.desc()).limit(15).all()
    )
    enquiries = Enquiry.query.order_by(Enquiry.created_at.desc()).limit(15).all()
    house_preds = HousePricePrediction.query.order_by(HousePricePrediction.created_at.desc()).limit(10).all()
    rent_preds = PGRentPrediction.query.order_by(PGRentPrediction.created_at.desc()).limit(10).all()

    districts = District.query.order_by(District.name.asc()).all()
    areas = Area.query.join(District).order_by(District.name.asc(), Area.name.asc()).limit(100).all()
    facilities = Facility.query.order_by(Facility.name.asc()).all()
    owners = PGOwner.query.order_by(PGOwner.created_at.desc()).limit(25).all()
    users = User.query.order_by(User.created_at.desc()).limit(25).all()

    area_form = AreaAdminForm()
    area_form.district_id.choices = [(d.id, d.name) for d in districts]
    facility_form = FacilityAdminForm()

    # Optional filtered PG table for verification tab
    status_filter = request.args.get("status", "").strip()
    pg_query = PGAccommodation.query
    if status_filter:
        pg_query = pg_query.filter_by(verification_status=status_filter)
    managed_pgs = pg_query.order_by(PGAccommodation.created_at.desc()).limit(50).all()

    recent_images = PGImage.query.order_by(PGImage.created_at.desc()).limit(16).all()

    stats = {
        "total_users": total_users,
        "total_owners": total_owners,
        "total_pgs": total_pgs,
        "verified_pgs": verified_pgs,
        "pending_pgs": pending_pgs,
        "available_beds": available_beds,
        "pending_requests": pending_requests,
        "mens": mens_count,
        "womens": womens_count,
        "coliving": coliving_count,
        "districts": len(districts),
        "reviews": Review.query.count(),
        "house_preds": HousePricePrediction.query.count(),
        "rent_preds": PGRentPrediction.query.count(),
    }

    return render_template(
        "admin_dashboard.html",
        stats=stats,
        district_pg_stats=district_pg_stats,
        recent_users=recent_users,
        recent_pgs=recent_pgs,
        pending_pg_list=pending_pg_list,
        managed_pgs=managed_pgs,
        allotment_list=allotment_list,
        enquiries=enquiries,
        house_preds=house_preds,
        rent_preds=rent_preds,
        districts=districts,
        areas=areas,
        facilities=facilities,
        owners=owners,
        users=users,
        recent_images=recent_images,
        area_form=area_form,
        facility_form=facility_form,
        status_filter=status_filter,
    )


@admin_bp.route("/pg/<int:pg_id>/verify", methods=["POST"])
@role_required("admin")
def verify_pg(pg_id):
    pg = PGAccommodation.query.get_or_404(pg_id)
    new_status = request.form.get("status", "Verified")
    if new_status not in ("Verified", "Rejected", "Pending Verification", "Inactive"):
        flash("Invalid status value.", "danger")
        return redirect(url_for("admin.dashboard"))

    pg.verification_status = new_status
    create_notification(
        pg.owner.user_id,
        f"Listing Status Updated: {pg.name}",
        f"An administrator updated your PG listing status to '{new_status}'.",
        category="success" if new_status == "Verified" else "warning",
        link=f"/owner/pg/{pg.id}/manage",
    )
    db.session.commit()
    flash(f"PG '{pg.name}' marked as {new_status}.", "success")
    return redirect(request.referrer or url_for("admin.dashboard"))


@admin_bp.route("/allotment/<int:req_id>/decide", methods=["POST"])
@role_required("admin")
def decide_allotment(req_id):
    decision = request.form.get("decision", "")
    note = request.form.get("note", "").strip()
    ok, msg = process_allotment_decision(req_id, decision, current_user, note)
    flash(msg, "success" if ok else "danger")
    return redirect(request.referrer or url_for("admin.dashboard"))


@admin_bp.route("/user/<int:user_id>/toggle-active", methods=["POST"])
@role_required("admin")
def toggle_user_active(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You cannot deactivate your own admin account.", "warning")
        return redirect(url_for("admin.dashboard"))
    user.is_active = not user.is_active
    db.session.commit()
    flash(f"User '{user.full_name}' is now {'Active' if user.is_active else 'Inactive'}.", "success")
    return redirect(request.referrer or url_for("admin.dashboard"))


@admin_bp.route("/owner/<int:owner_id>/verify", methods=["POST"])
@role_required("admin")
def verify_owner(owner_id):
    owner = PGOwner.query.get_or_404(owner_id)
    status = request.form.get("status", "Verified")
    if status in ("Verified", "Pending Verification", "Rejected"):
        owner.verification_status = status
        db.session.commit()
        flash(f"Owner '{owner.business_name}' updated to {status}.", "success")
    return redirect(request.referrer or url_for("admin.dashboard"))


@admin_bp.route("/area/add", methods=["POST"])
@role_required("admin")
def add_area():
    form = AreaAdminForm()
    form.district_id.choices = [(d.id, d.name) for d in District.query.order_by(District.name.asc()).all()]
    if form.validate_on_submit():
        exists = Area.query.filter_by(district_id=form.district_id.data, name=form.name.data.strip()).first()
        if exists:
            flash("Area already exists in that district.", "warning")
        else:
            db.session.add(
                Area(
                    district_id=form.district_id.data,
                    name=form.name.data.strip(),
                    pincode=(form.pincode.data or "").strip(),
                )
            )
            db.session.commit()
            flash("Area added successfully.", "success")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/facility/add", methods=["POST"])
@role_required("admin")
def add_facility():
    form = FacilityAdminForm()
    if form.validate_on_submit():
        exists = Facility.query.filter_by(name=form.name.data.strip()).first()
        if exists:
            flash("Facility already exists.", "warning")
        else:
            db.session.add(
                Facility(
                    name=form.name.data.strip(),
                    icon_class=form.icon_class.data.strip(),
                    category=form.category.data,
                )
            )
            db.session.commit()
            flash("Facility added successfully.", "success")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/district/<int:district_id>/update-cover", methods=["POST"])
@role_required("admin")
def update_district_cover(district_id):
    district = District.query.get_or_404(district_id)
    f = request.files.get("cover_photo")
    if f and f.filename:
        rel_path, err = save_uploaded_image(f, subfolder="districts")
        if err:
            flash(err, "danger")
        else:
            district.cover_image = "/" + rel_path
            db.session.commit()
            flash(f"Updated cover image for {district.name}.", "success")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/enquiry/<int:enq_id>/status", methods=["POST"])
@role_required("admin")
def update_enquiry_status(enq_id):
    enq = Enquiry.query.get_or_404(enq_id)
    status = request.form.get("status", "Reviewed")
    if status in ("New", "Reviewed", "Closed"):
        enq.status = status
        db.session.commit()
        flash("Enquiry status updated.", "success")
    return redirect(request.referrer or url_for("admin.dashboard"))
