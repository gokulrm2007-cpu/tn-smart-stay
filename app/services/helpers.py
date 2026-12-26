import os
import re
import uuid
from functools import wraps
from datetime import datetime, timezone
from flask import abort, current_app, flash, redirect, url_for
from flask_login import current_user
from werkzeug.utils import secure_filename
from PIL import Image

from app.extensions import db
from app.models import (
    AllotmentRequest,
    Availability,
    Notification,
    PGAccommodation,
    Room,
    utcnow,
)


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    return text.strip("-") or "item"


def unique_slug(model_cls, base_text: str) -> str:
    base = slugify(base_text)
    slug = base
    idx = 1
    while model_cls.query.filter_by(slug=slug).first() is not None:
        slug = f"{base}-{idx}"
        idx += 1
    return slug


def format_inr(amount) -> str:
    try:
        num = float(amount)
    except (TypeError, ValueError):
        return "₹0"
    if num >= 10000000:
        return f"₹{num / 10000000:.2f} Cr"
    if num >= 100000:
        return f"₹{num / 100000:.2f} L"
    # Indian comma formatting for < 1 lakh
    s = str(int(round(num)))
    if len(s) <= 3:
        return f"₹{s}"
    last3 = s[-3:]
    rest = s[:-3]
    parts = []
    while len(rest) > 2:
        parts.append(rest[-2:])
        rest = rest[:-2]
    if rest:
        parts.append(rest)
    parts.reverse()
    return f"₹{','.join(parts)},{last3}"


def role_required(*allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                flash("Please sign in to access this page.", "warning")
                return redirect(url_for("auth.login"))
            if not current_user.is_active:
                abort(403)
            if current_user.role_name not in allowed_roles:
                flash("You do not have permission to access that section.", "danger")
                abort(403)
            return view_func(*args, **kwargs)

        return wrapped

    return decorator


def allowed_image_file(filename: str) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_IMAGE_EXTENSIONS"]


def save_uploaded_image(file_storage, subfolder: str = "pg") -> tuple[str | None, str | None]:
    """
    Validate, verify real image bytes via Pillow, resize if huge, and save safely.
    Returns (relative_upload_path, error_message).
    """
    if not file_storage or not file_storage.filename:
        return None, "No file selected."

    orig_name = secure_filename(file_storage.filename)
    if not allowed_image_file(orig_name):
        return None, "Invalid file type. Allowed formats: PNG, JPG, JPEG, WEBP."

    ext = orig_name.rsplit(".", 1)[1].lower()
    if ext == "jpeg":
        ext = "jpg"

    try:
        file_storage.stream.seek(0)
        with Image.open(file_storage.stream) as img:
            img.verify()
        file_storage.stream.seek(0)
        with Image.open(file_storage.stream) as img:
            img = img.convert("RGB")
            img.thumbnail((1600, 1200))
            safe_name = f"{uuid.uuid4().hex}.{ext}"
            target_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], subfolder)
            os.makedirs(target_dir, exist_ok=True)
            abs_path = os.path.join(target_dir, safe_name)
            save_fmt = "JPEG" if ext == "jpg" else ext.upper()
            img.save(abs_path, format=save_fmt, quality=86, optimize=True)
    except Exception:
        return None, "Uploaded file could not be verified as a valid image."

    rel_path = f"uploads/{subfolder}/{safe_name}"
    return rel_path, None


def create_notification(user_id: int, title: str, message: str, category: str = "info", link: str = None):
    notif = Notification(
        user_id=user_id,
        title=title[:140],
        message=message[:400],
        category=category,
        link=link,
    )
    db.session.add(notif)
    return notif


def generate_request_code() -> str:
    return f"TNS-{datetime.now(timezone.utc).strftime('%y%m')}-{uuid.uuid4().hex[:6].upper()}"


def process_allotment_decision(req_id: int, decision: str, actor_user, note: str = "") -> tuple[bool, str]:
    """
    Transactional approval / rejection / cancellation of a room allotment request.
    Prevents double allocation by locking the room/availability rows (on MySQL) and
    atomically checking available_beds > 0 before decrementing.
    """
    if decision not in ("Approved", "Rejected", "Cancelled"):
        return False, "Invalid decision status."

    try:
        req = AllotmentRequest.query.filter_by(id=req_id).with_for_update().first()
        if not req:
            return False, "Allotment request not found."

        if decision == "Cancelled":
            if req.status != "Pending" and req.status != "Approved":
                return False, f"Cannot cancel a request that is already {req.status}."
            if req.status == "Approved":
                avail = Availability.query.filter_by(room_id=req.room_id).with_for_update().first()
                room = Room.query.filter_by(id=req.room_id).with_for_update().first()
                if avail and room:
                    avail.available_beds = min(room.total_beds, avail.available_beds + 1)
                    room.occupied_beds = max(0, room.occupied_beds - 1)
                    avail.last_updated_at = utcnow()
                    avail.updated_by_id = actor_user.id
                    req.pg.last_availability_update = utcnow()
            req.status = "Cancelled"
            req.decision_note = (note or "Cancelled by user").strip()[:255]
            req.decided_by_id = actor_user.id
            req.decided_at = utcnow()
            db.session.commit()
            return True, "Allotment request cancelled and bed availability synced."

        if req.status != "Pending":
            return False, f"This request has already been processed ({req.status})."

        if decision == "Rejected":
            req.status = "Rejected"
            req.decision_note = (note or "Request rejected by owner/admin.").strip()[:255]
            req.decided_by_id = actor_user.id
            req.decided_at = utcnow()
            create_notification(
                req.user_id,
                f"Request {req.request_code} Rejected",
                f"Your allotment request for {req.pg.name} ({req.room.room_type}) was not approved. {req.decision_note}",
                category="warning",
                link="/profile",
            )
            db.session.commit()
            return True, "Allotment request rejected."

        # Approved: atomic bed check & decrement
        room = Room.query.filter_by(id=req.room_id).with_for_update().first()
        avail = Availability.query.filter_by(room_id=req.room_id).with_for_update().first()
        if not room:
            db.session.rollback()
            return False, "Associated room record no longer exists."

        if not avail:
            avail = Availability(
                room_id=room.id,
                total_beds=room.total_beds,
                available_beds=max(0, room.total_beds - room.occupied_beds),
                last_updated_at=utcnow(),
                updated_by_id=actor_user.id,
            )
            db.session.add(avail)
            db.session.flush()

        if avail.available_beds <= 0:
            db.session.rollback()
            return (
                False,
                "Cannot approve: no available beds left in this room type. Confirmed capacity is full.",
            )

        avail.available_beds -= 1
        room.occupied_beds = min(room.total_beds, room.occupied_beds + 1)
        now = utcnow()
        avail.last_updated_at = now
        avail.updated_by_id = actor_user.id
        req.pg.last_availability_update = now

        req.status = "Approved"
        req.decision_note = (note or "Bed reserved provisionally. Contact owner to finalize.").strip()[:255]
        req.decided_by_id = actor_user.id
        req.decided_at = now

        create_notification(
            req.user_id,
            f"Request {req.request_code} Approved!",
            f"Your {req.room.room_type} bed request at {req.pg.name} was approved. Please confirm move-in with the PG owner.",
            category="success",
            link="/profile",
        )
        db.session.commit()
        return True, f"Allotment approved! Remaining beds in {room.room_type}: {avail.available_beds}."
    except Exception as exc:
        db.session.rollback()
        return False, f"Database transaction failed: {exc}"
