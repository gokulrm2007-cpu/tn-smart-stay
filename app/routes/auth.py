from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.extensions import db
from app.forms.forms import LoginForm, RegisterOwnerForm, RegisterUserForm
from app.models import (
    AllotmentRequest,
    HousePricePrediction,
    Notification,
    PGOwner,
    PGRentPrediction,
    Role,
    User,
)
from app.services.helpers import create_notification, process_allotment_decision

auth_bp = Blueprint("auth", __name__)


def _get_or_create_role(name: str, description: str = "") -> Role:
    role = Role.query.filter_by(name=name).first()
    if not role:
        role = Role(name=name, description=description)
        db.session.add(role)
        db.session.commit()
    return role


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(_post_login_redirect(current_user))

    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(form.password.data):
            flash("Invalid email address or password.", "danger")
            return render_template("login.html", form=form)
        if not user.is_active:
            flash("Your account has been deactivated. Please contact the administrator.", "danger")
            return render_template("login.html", form=form)

        login_user(user, remember=form.remember_me.data)
        flash(f"Welcome back, {user.full_name}!", "success")
        next_page = request.args.get("next", "")
        if next_page and next_page.startswith("/") and not next_page.startswith("//"):
            return redirect(next_page)
        return redirect(_post_login_redirect(user))

    return render_template("login.html", form=form)


@auth_bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if current_user.is_authenticated:
        if current_user.is_admin:
            return redirect(url_for("admin.dashboard"))
        flash("You are signed in as a non-admin account. Please sign out first to access Admin Login.", "warning")
        return redirect(url_for("auth.profile"))

    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(form.password.data):
            flash("Invalid administrator email or password.", "danger")
            return render_template("admin_login.html", form=form)
        if not user.is_active:
            flash("This administrator account is disabled.", "danger")
            return render_template("admin_login.html", form=form)
        if not user.is_admin:
            flash("Access denied: this login is for administrators only. Use User Login instead.", "danger")
            return render_template("admin_login.html", form=form)

        login_user(user, remember=form.remember_me.data)
        flash(f"Administrator sign-in successful. Welcome, {user.full_name}!", "success")
        return redirect(url_for("admin.dashboard"))

    return render_template("admin_login.html", form=form)


def _post_login_redirect(user: User) -> str:
    if user.is_admin:
        return url_for("admin.dashboard")
    if user.is_owner:
        return url_for("owner.dashboard")
    return url_for("auth.profile")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    form = RegisterUserForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists. Please sign in.", "warning")
            return render_template("register.html", form=form)

        role = _get_or_create_role("user", "Standard tenant/resident user")
        user = User(
            role_id=role.id,
            full_name=form.full_name.data.strip(),
            email=email,
            phone=form.phone.data.strip(),
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()
        create_notification(
            user.id,
            "Welcome to TN Smart Stay!",
            "Explore PG accommodations across all 38 districts of Tamil Nadu and try our smart price predictors.",
            category="success",
            link="/districts",
        )
        db.session.commit()
        login_user(user)
        flash("Account created successfully! Welcome to TN Smart Stay.", "success")
        return redirect(url_for("auth.profile"))

    return render_template("register.html", form=form)


@auth_bp.route("/register-owner", methods=["GET", "POST"])
def register_owner():
    if current_user.is_authenticated:
        if current_user.is_owner:
            return redirect(url_for("owner.dashboard"))
        flash("You are already signed in as a different role. Sign out first to register a PG Owner account.", "info")
        return redirect(url_for("auth.profile"))

    form = RegisterOwnerForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "warning")
            return render_template("register_owner.html", form=form)

        role = _get_or_create_role("owner", "PG property owner")
        user = User(
            role_id=role.id,
            full_name=form.full_name.data.strip(),
            email=email,
            phone=form.phone.data.strip(),
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()

        owner = PGOwner(
            user_id=user.id,
            business_name=form.business_name.data.strip(),
            contact_phone=form.phone.data.strip(),
            address=form.address.data.strip(),
            id_proof_note=(form.id_proof_note.data or "").strip(),
            verification_status="Pending Verification",
        )
        db.session.add(owner)
        create_notification(
            user.id,
            "PG Owner Account Created",
            "You can now list your PG properties, upload photos, and manage bed availability. Listings show the Verified badge after admin review.",
            category="info",
            link="/owner/dashboard",
        )
        db.session.commit()
        login_user(user)
        flash("PG Owner account created! You can now add your first PG listing.", "success")
        return redirect(url_for("owner.dashboard"))

    return render_template("register_owner.html", form=form)


@auth_bp.route("/logout", methods=["POST", "GET"])
@login_required
def logout():
    logout_user()
    flash("You have been signed out safely.", "info")
    return redirect(url_for("main.home"))


@auth_bp.route("/profile")
@login_required
def profile():
    requests = (
        AllotmentRequest.query.filter_by(user_id=current_user.id)
        .order_by(AllotmentRequest.created_at.desc())
        .all()
    )
    house_preds = (
        HousePricePrediction.query.filter_by(user_id=current_user.id)
        .order_by(HousePricePrediction.created_at.desc())
        .limit(10)
        .all()
    )
    rent_preds = (
        PGRentPrediction.query.filter_by(user_id=current_user.id)
        .order_by(PGRentPrediction.created_at.desc())
        .limit(10)
        .all()
    )
    notifications = (
        Notification.query.filter_by(user_id=current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(15)
        .all()
    )
    return render_template(
        "profile.html",
        requests=requests,
        house_preds=house_preds,
        rent_preds=rent_preds,
        notifications=notifications,
    )


@auth_bp.route("/allotment/<int:req_id>/cancel", methods=["POST"])
@login_required
def cancel_allotment(req_id):
    req = AllotmentRequest.query.get_or_404(req_id)
    if req.user_id != current_user.id and not current_user.is_admin:
        flash("You can only cancel your own allotment requests.", "danger")
        return redirect(url_for("auth.profile"))

    ok, msg = process_allotment_decision(req.id, "Cancelled", current_user, "Cancelled by applicant.")
    flash(msg, "success" if ok else "danger")
    return redirect(url_for("auth.profile"))


@auth_bp.route("/notifications/read-all", methods=["POST"])
@login_required
def mark_notifications_read():
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({"is_read": True})
    db.session.commit()
    flash("All notifications marked as read.", "success")
    return redirect(request.referrer or url_for("auth.profile"))
