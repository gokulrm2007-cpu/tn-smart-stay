import os
from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user

from app.extensions import db
from app.forms.forms import PGForm, RoomForm
from app.models import (
    AllotmentRequest,
    Area,
    Availability,
    District,
    Facility,
    PGAccommodation,
    PGImage,
    PGOwner,
    Room,
    utcnow,
)
from app.services.helpers import (
    process_allotment_decision,
    role_required,
    save_uploaded_image,
    unique_slug,
)

owner_bp = Blueprint("owner", __name__, url_prefix="/owner")

ROOM_SHARING_MAP = {
    "Single": 1,
    "Double": 2,
    "Triple": 3,
    "Four Sharing": 4,
}


def _get_owner_profile():
    owner = PGOwner.query.filter_by(user_id=current_user.id).first()
    if not owner and current_user.is_admin:
        # Admins may view owner dashboard if needed
        return PGOwner.query.first()
    return owner


@owner_bp.route("/dashboard")
@role_required("owner", "admin")
def dashboard():
    owner = _get_owner_profile()
    if not owner:
        flash("Owner profile not found. Please register a PG Owner account.", "warning")
        return redirect(url_for("auth.register_owner"))

    pgs = (
        PGAccommodation.query.filter_by(owner_id=owner.id)
        .order_by(PGAccommodation.created_at.desc())
        .all()
    )
    pg_ids = [p.id for p in pgs]
    allotment_requests = (
        AllotmentRequest.query.filter(AllotmentRequest.pg_id.in_(pg_ids))
        .order_by(AllotmentRequest.created_at.desc())
        .all()
        if pg_ids
        else []
    )
    stats = {
        "total_pgs": len(pgs),
        "verified": sum(1 for p in pgs if p.verification_status == "Verified"),
        "pending": sum(1 for p in pgs if p.verification_status == "Pending Verification"),
        "available_beds": sum(p.total_available_beds for p in pgs),
        "pending_requests": sum(1 for r in allotment_requests if r.status == "Pending"),
    }
    return render_template(
        "owner_dashboard.html",
        owner=owner,
        pgs=pgs,
        allotment_requests=allotment_requests,
        stats=stats,
    )


def _get_or_create_area(district_id: int, area_name: str, pincode: str = "") -> Area:
    name = area_name.strip()
    existing = Area.query.filter(
        Area.district_id == district_id, db.func.lower(Area.name) == name.lower()
    ).first()
    if existing:
        return existing
    area = Area(district_id=district_id, name=name, pincode=(pincode or "").strip())
    db.session.add(area)
    db.session.flush()
    return area


@owner_bp.route("/pg/new", methods=["GET", "POST"])
@role_required("owner", "admin")
def create_pg():
    owner = _get_owner_profile()
    if not owner:
        flash("Owner profile required to create a listing.", "danger")
        return redirect(url_for("main.home"))

    form = PGForm()
    districts = District.query.order_by(District.name.asc()).all()
    form.district_id.choices = [(d.id, d.name) for d in districts]
    facilities = Facility.query.order_by(Facility.name.asc()).all()

    if form.validate_on_submit():
        district = db.session.get(District, form.district_id.data)
        area = _get_or_create_area(district.id, form.area_name.data, form.pincode.data)

        pg = PGAccommodation(
            owner_id=owner.id,
            district_id=district.id,
            area_id=area.id,
            name=form.name.data.strip(),
            slug=unique_slug(PGAccommodation, f"{form.name.data} {district.name}"),
            category=form.category.data,
            policy_notes=(form.policy_notes.data or "").strip(),
            full_address=form.full_address.data.strip(),
            latitude=form.latitude.data if form.latitude.data is not None else district.latitude,
            longitude=form.longitude.data if form.longitude.data is not None else district.longitude,
            min_rent=0,
            max_rent=0,
            security_deposit=form.security_deposit.data or 0,
            food_available=form.food_available.data,
            food_details=(form.food_details.data or "").strip(),
            ac_available=form.ac_available.data,
            furnished_status=form.furnished_status.data,
            description=form.description.data.strip(),
            rules=(form.rules.data or "").strip(),
            security_details=(form.security_details.data or "").strip(),
            verification_status="Pending Verification",
            is_sample=False,
            last_availability_update=utcnow(),
        )

        # Selected facilities
        fac_ids = request.form.getlist("facility_ids", type=int)
        if fac_ids:
            pg.facilities = Facility.query.filter(Facility.id.in_(fac_ids)).all()

        db.session.add(pg)
        db.session.flush()

        # Optional initial room from quick fields
        init_room_type = request.form.get("init_room_type", "Double")
        init_rent = request.form.get("init_monthly_rent", type=int) or 6500
        init_total = request.form.get("init_total_beds", type=int) or 6
        init_avail = request.form.get("init_available_beds", type=int)
        if init_avail is None:
            init_avail = init_total
        init_avail = max(0, min(init_total, init_avail))

        room = Room(
            pg_id=pg.id,
            room_type=init_room_type if init_room_type in ROOM_SHARING_MAP else "Double",
            sharing_count=ROOM_SHARING_MAP.get(init_room_type, 2),
            monthly_rent=max(1500, init_rent),
            is_ac=bool(form.ac_available.data),
            attached_bathroom=True,
            total_beds=max(1, init_total),
            occupied_beds=max(0, init_total - init_avail),
        )
        db.session.add(room)
        db.session.flush()
        db.session.add(
            Availability(
                room_id=room.id,
                total_beds=room.total_beds,
                available_beds=init_avail,
                last_updated_at=utcnow(),
                updated_by_id=current_user.id,
            )
        )
        pg.min_rent = room.monthly_rent
        pg.max_rent = room.monthly_rent

        # Multi-photo uploads
        uploaded_count = 0
        for idx, f in enumerate(request.files.getlist("photos")):
            if f and f.filename:
                rel_path, err = save_uploaded_image(f, subfolder="pg")
                if err:
                    flash(f"Skipped {f.filename}: {err}", "warning")
                    continue
                db.session.add(
                    PGImage(
                        pg_id=pg.id,
                        image_path=rel_path,
                        image_type="building" if idx == 0 else "other",
                        caption=f"{pg.name} photo {idx + 1}",
                        is_primary=(idx == 0),
                        sort_order=idx,
                        uploaded_by_id=current_user.id,
                    )
                )
                uploaded_count += 1

        db.session.commit()
        flash(
            f"PG '{pg.name}' submitted ({uploaded_count} photo(s) uploaded)! It is Pending Verification by an administrator.",
            "success",
        )
        return redirect(url_for("owner.manage_pg", pg_id=pg.id))

    return render_template("owner_pg_form.html", form=form, facilities=facilities, pg=None, selected_fac_ids=set())


@owner_bp.route("/pg/<int:pg_id>/manage", methods=["GET", "POST"])
@role_required("owner", "admin")
def manage_pg(pg_id):
    pg = PGAccommodation.query.get_or_404(pg_id)
    if not current_user.is_admin and pg.owner.user_id != current_user.id:
        flash("You can only manage your own PG listings.", "danger")
        return redirect(url_for("owner.dashboard"))

    form = PGForm(obj=pg)
    districts = District.query.order_by(District.name.asc()).all()
    form.district_id.choices = [(d.id, d.name) for d in districts]
    if not form.is_submitted():
        form.area_name.data = pg.area.name
        form.pincode.data = pg.area.pincode or ""

    room_form = RoomForm()
    facilities = Facility.query.order_by(Facility.name.asc()).all()
    selected_fac_ids = {f.id for f in pg.facilities}

    if form.validate_on_submit():
        district = db.session.get(District, form.district_id.data)
        area = _get_or_create_area(district.id, form.area_name.data, form.pincode.data)
        pg.name = form.name.data.strip()
        pg.district_id = district.id
        pg.area_id = area.id
        pg.category = form.category.data
        pg.policy_notes = (form.policy_notes.data or "").strip()
        pg.full_address = form.full_address.data.strip()
        pg.latitude = form.latitude.data if form.latitude.data is not None else pg.latitude
        pg.longitude = form.longitude.data if form.longitude.data is not None else pg.longitude
        pg.security_deposit = form.security_deposit.data or 0
        pg.food_available = form.food_available.data
        pg.food_details = (form.food_details.data or "").strip()
        pg.ac_available = form.ac_available.data
        pg.furnished_status = form.furnished_status.data
        pg.description = form.description.data.strip()
        pg.rules = (form.rules.data or "").strip()
        pg.security_details = (form.security_details.data or "").strip()

        fac_ids = request.form.getlist("facility_ids", type=int)
        pg.facilities = Facility.query.filter(Facility.id.in_(fac_ids)).all() if fac_ids else []

        # Optional extra photos uploaded via edit form
        for f in request.files.getlist("photos"):
            if f and f.filename:
                rel_path, err = save_uploaded_image(f, subfolder="pg")
                if err:
                    flash(f"Skipped {f.filename}: {err}", "warning")
                    continue
                is_first = len(pg.images) == 0
                db.session.add(
                    PGImage(
                        pg_id=pg.id,
                        image_path=rel_path,
                        image_type="other",
                        caption=f"{pg.name} gallery",
                        is_primary=is_first,
                        sort_order=len(pg.images),
                        uploaded_by_id=current_user.id,
                    )
                )

        db.session.commit()
        flash("PG details updated successfully!", "success")
        return redirect(url_for("owner.manage_pg", pg_id=pg.id))

    return render_template(
        "owner_manage_pg.html",
        pg=pg,
        form=form,
        room_form=room_form,
        facilities=facilities,
        selected_fac_ids=selected_fac_ids,
    )


@owner_bp.route("/pg/<int:pg_id>/rooms/add", methods=["POST"])
@role_required("owner", "admin")
def add_room(pg_id):
    pg = PGAccommodation.query.get_or_404(pg_id)
    if not current_user.is_admin and pg.owner.user_id != current_user.id:
        flash("Unauthorized action.", "danger")
        return redirect(url_for("owner.dashboard"))

    form = RoomForm()
    if form.validate_on_submit():
        room = Room(
            pg_id=pg.id,
            room_type=form.room_type.data,
            sharing_count=ROOM_SHARING_MAP.get(form.room_type.data, 2),
            monthly_rent=form.monthly_rent.data,
            is_ac=form.is_ac.data,
            attached_bathroom=form.attached_bathroom.data,
            total_beds=form.total_beds.data,
            occupied_beds=form.total_beds.data - form.available_beds.data,
        )
        db.session.add(room)
        db.session.flush()
        now = utcnow()
        db.session.add(
            Availability(
                room_id=room.id,
                total_beds=room.total_beds,
                available_beds=form.available_beds.data,
                last_updated_at=now,
                updated_by_id=current_user.id,
            )
        )
        pg.last_availability_update = now
        pg.sync_rent_bounds()
        db.session.commit()
        flash(f"Added {room.room_type} room type.", "success")
    else:
        for field_errs in form.errors.values():
            for e in field_errs:
                flash(e, "danger")
    return redirect(url_for("owner.manage_pg", pg_id=pg.id) + "#rooms-tab")


@owner_bp.route("/room/<int:room_id>/update-availability", methods=["POST"])
@role_required("owner", "admin")
def update_availability(room_id):
    room = Room.query.get_or_404(room_id)
    pg = room.pg
    if not current_user.is_admin and pg.owner.user_id != current_user.id:
        flash("Unauthorized action.", "danger")
        return redirect(url_for("owner.dashboard"))

    total_beds = request.form.get("total_beds", type=int)
    available_beds = request.form.get("available_beds", type=int)
    monthly_rent = request.form.get("monthly_rent", type=int)

    if total_beds is None or available_beds is None or total_beds < 1 or available_beds < 0 or available_beds > total_beds:
        flash("Invalid bed count. Available beds must be between 0 and total beds.", "danger")
        return redirect(url_for("owner.manage_pg", pg_id=pg.id))

    now = utcnow()
    room.total_beds = total_beds
    room.occupied_beds = total_beds - available_beds
    if monthly_rent and monthly_rent >= 1500:
        room.monthly_rent = monthly_rent

    if not room.availability:
        room.availability = Availability(
            room_id=room.id,
            total_beds=total_beds,
            available_beds=available_beds,
            last_updated_at=now,
            updated_by_id=current_user.id,
        )
    else:
        room.availability.total_beds = total_beds
        room.availability.available_beds = available_beds
        room.availability.last_updated_at = now
        room.availability.updated_by_id = current_user.id

    pg.last_availability_update = now
    pg.sync_rent_bounds()
    db.session.commit()
    flash(f"Updated availability for {room.room_type}: {available_beds}/{total_beds} beds available.", "success")
    return redirect(url_for("owner.manage_pg", pg_id=pg.id))


@owner_bp.route("/pg/<int:pg_id>/upload-images", methods=["POST"])
@role_required("owner", "admin")
def upload_images(pg_id):
    pg = PGAccommodation.query.get_or_404(pg_id)
    if not current_user.is_admin and pg.owner.user_id != current_user.id:
        flash("Unauthorized action.", "danger")
        return redirect(url_for("owner.dashboard"))

    img_type = request.form.get("image_type", "other")
    caption = request.form.get("caption", "").strip()
    files = request.files.getlist("photos")
    saved = 0
    for f in files:
        if f and f.filename:
            rel_path, err = save_uploaded_image(f, subfolder="pg")
            if err:
                flash(f"Skipped {f.filename}: {err}", "warning")
                continue
            db.session.add(
                PGImage(
                    pg_id=pg.id,
                    image_path=rel_path,
                    image_type=img_type,
                    caption=caption or f"{pg.name} ({img_type})",
                    is_primary=(len(pg.images) == 0 and saved == 0),
                    sort_order=len(pg.images) + saved,
                    uploaded_by_id=current_user.id,
                )
            )
            saved += 1
    db.session.commit()
    flash(f"Uploaded {saved} image(s) successfully." if saved else "No valid images uploaded.", "success" if saved else "warning")
    return redirect(url_for("owner.manage_pg", pg_id=pg.id))


@owner_bp.route("/image/<int:image_id>/delete", methods=["POST"])
@role_required("owner", "admin")
def delete_image(image_id):
    img = PGImage.query.get_or_404(image_id)
    pg = img.pg
    if not current_user.is_admin and pg.owner.user_id != current_user.id:
        flash("Unauthorized action.", "danger")
        return redirect(url_for("owner.dashboard"))

    if img.image_path.startswith("uploads/"):
        abs_path = os.path.join(current_app.root_path, "..", img.image_path)
        if os.path.exists(abs_path):
            try:
                os.remove(abs_path)
            except OSError:
                pass
    db.session.delete(img)
    db.session.commit()
    flash("Image removed.", "info")
    return redirect(request.referrer or url_for("owner.manage_pg", pg_id=pg.id))


@owner_bp.route("/allotment/<int:req_id>/decide", methods=["POST"])
@role_required("owner", "admin")
def decide_allotment(req_id):
    req = AllotmentRequest.query.get_or_404(req_id)
    if not current_user.is_admin and req.pg.owner.user_id != current_user.id:
        flash("Unauthorized action.", "danger")
        return redirect(url_for("owner.dashboard"))

    decision = request.form.get("decision", "")
    note = request.form.get("note", "").strip()
    ok, msg = process_allotment_decision(req.id, decision, current_user, note)
    flash(msg, "success" if ok else "danger")
    return redirect(request.referrer or url_for("owner.dashboard"))
