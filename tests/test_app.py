# -*- coding: utf-8 -*-
"""
Comprehensive automated pytest suite for TN Smart Stay.
Covers: auth, RBAC, 38 district pages, multi-filter search, owner CRUD,
image upload security, transactional bed allotment & double-booking prevention,
admin verification, REST APIs, and both ML prediction pipelines.
"""

import io
import os
import sys
from datetime import date, timedelta
import pytest
from PIL import Image

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE_DIR)

from app import create_app
from app.extensions import db
from app.models import (
    AllotmentRequest,
    Area,
    Availability,
    District,
    Facility,
    PGAccommodation,
    PGImage,
    PGOwner,
    Role,
    Room,
    User,
)
from app.services.helpers import generate_request_code, process_allotment_decision, slugify
from app.services.tn_data import FACILITIES_SEED, TN_DISTRICTS


@pytest.fixture
def app():
    os.environ["FLASK_ENV"] = "testing"
    flask_app = create_app("testing")
    flask_app.config["UPLOAD_FOLDER"] = os.path.join(BASE_DIR, "tests", "tmp_uploads")
    flask_app.config["PG_UPLOAD_FOLDER"] = os.path.join(flask_app.config["UPLOAD_FOLDER"], "pg")
    flask_app.config["DISTRICT_UPLOAD_FOLDER"] = os.path.join(flask_app.config["UPLOAD_FOLDER"], "districts")

    with flask_app.app_context():
        db.create_all()
        _seed_minimal_fixture()
        yield flask_app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def _seed_minimal_fixture():
    r_user = Role(name="user", description="Resident")
    r_owner = Role(name="owner", description="Owner")
    r_admin = Role(name="admin", description="Admin")
    db.session.add_all([r_user, r_owner, r_admin])
    db.session.flush()

    u_user = User(role_id=r_user.id, full_name="Test Resident", email="resident@test.com", phone="9999900001")
    u_user.set_password("TestPass@123")
    u_owner = User(role_id=r_owner.id, full_name="Test Owner", email="owner@test.com", phone="9999900002")
    u_owner.set_password("OwnerPass@123")
    u_admin = User(role_id=r_admin.id, full_name="Test Admin", email="admin@test.com", phone="9999900003")
    u_admin.set_password("AdminPass@123")
    db.session.add_all([u_user, u_owner, u_admin])
    db.session.flush()

    owner = PGOwner(
        user_id=u_owner.id,
        business_name="Test Stay Ops",
        contact_phone="9999900002",
        address="Chennai",
        verification_status="Verified",
    )
    db.session.add(owner)

    for fname, icon, cat in FACILITIES_SEED[:6]:
        db.session.add(Facility(name=fname, icon_class=icon, category=cat))

    for d in TN_DISTRICTS:
        dist = District(
            name=d["name"],
            slug=slugify(d["name"]),
            region=d["region"],
            tagline=d["tagline"],
            description=d["description"],
            cover_image=f"/static/images/districts/{slugify(d['name'])}.jpg",
            latitude=d["lat"],
            longitude=d["lng"],
        )
        db.session.add(dist)
        db.session.flush()
        aname, pin = d["areas"][0]
        area = Area(district_id=dist.id, name=aname, pincode=pin)
        db.session.add(area)
        db.session.flush()

        cat = "Men's" if d["name"] in ("Chennai", "Salem") else ("Women's" if d["name"] == "Coimbatore" else "Co-Living")
        pg = PGAccommodation(
            owner_id=owner.id,
            district_id=dist.id,
            area_id=area.id,
            name=f"Demo PG {d['name']}",
            slug=f"demo-pg-{slugify(d['name'])}",
            category=cat,
            full_address=f"1 Main Rd, {aname}, {d['name']}",
            latitude=d["lat"],
            longitude=d["lng"],
            min_rent=7000 if d["name"] == "Chennai" else 5500,
            max_rent=11000,
            food_available=(d["name"] != "Salem"),
            ac_available=(d["name"] == "Chennai"),
            furnished_status="Furnished",
            description="Sample PG for automated test verification.",
            verification_status="Verified" if d["name"] != "Madurai" else "Pending Verification",
            is_sample=True,
        )
        db.session.add(pg)
        db.session.flush()

        room = Room(
            pg_id=pg.id,
            room_type="Single" if d["name"] == "Chennai" else "Double",
            sharing_count=1 if d["name"] == "Chennai" else 2,
            monthly_rent=pg.min_rent,
            is_ac=pg.ac_available,
            attached_bathroom=True,
            total_beds=2,
            occupied_beds=1,
        )
        db.session.add(room)
        db.session.flush()
        db.session.add(Availability(room_id=room.id, total_beds=2, available_beds=1))

    db.session.commit()


def _login(client, email, password):
    return client.post("/login", data={"email": email, "password": password}, follow_redirects=True)


def _make_png_bytes():
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color=(15, 118, 110)).save(buf, format="PNG")
    buf.seek(0)
    return buf


def test_home_and_static_pages(client):
    hz = client.get("/healthz")
    assert hz.status_code == 200
    assert hz.get_json()["database"] == "connected"
    assert client.get("/").status_code == 200
    assert client.get("/about").status_code == 200
    assert client.get("/contact").status_code == 200
    assert client.get("/mens-pg").status_code == 200
    assert client.get("/womens-pg").status_code == 200
    assert client.get("/co-living-pg").status_code == 200


def test_all_38_district_pages(app, client):
    resp = client.get("/districts")
    assert resp.status_code == 200
    with app.app_context():
        districts = District.query.all()
        assert len(districts) == 38
        for d in districts:
            r = client.get(f"/districts/{d.slug}")
            assert r.status_code == 200, f"District page failed for {d.name}"
            assert d.name.encode() in r.data


def test_search_and_multi_filter_api(app, client):
    with app.app_context():
        chennai = District.query.filter_by(name="Chennai").first()
        r = client.get(f"/api/pgs?district_id={chennai.id}&category=Men's&ac=1&food=1&verified=1")
        assert r.status_code == 200
        data = r.get_json()
        assert data["total"] == 1
        assert data["items"][0]["district"] == "Chennai"

        # Empty match check
        r_empty = client.get(f"/api/pgs?district_id={chennai.id}&category=Women's")
        assert r_empty.get_json()["total"] == 0


def test_registration_and_login_flow(app, client):
    res = client.post(
        "/register",
        data={
            "full_name": "New Student",
            "email": "student@example.com",
            "phone": "9876543210",
            "password": "StrongPassword1!",
            "confirm_password": "StrongPassword1!",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Account created" in res.data
    client.get("/logout")
    bad = _login(client, "student@example.com", "WrongPass")
    assert b"Invalid email address or password" in bad.data
    good = _login(client, "student@example.com", "StrongPassword1!")
    assert b"Welcome back" in good.data


def test_rbac_protects_admin_and_owner_routes(client):
    # Anonymous redirected
    assert client.get("/admin/dashboard").status_code == 302
    assert client.get("/owner/dashboard").status_code == 302

    # Ordinary resident gets 403 on admin & owner
    _login(client, "resident@test.com", "TestPass@123")
    assert client.get("/admin/dashboard").status_code == 403
    assert client.get("/owner/dashboard").status_code == 403
    client.get("/logout")

    # Admin accesses dashboard
    _login(client, "admin@test.com", "AdminPass@123")
    assert client.get("/admin/dashboard").status_code == 200


def test_separate_admin_login(client):
    assert client.get("/admin/login").status_code == 200
    # Ordinary resident rejected from dedicated Admin Login
    r_bad = client.post(
        "/admin/login",
        data={"email": "resident@test.com", "password": "TestPass@123"},
        follow_redirects=True,
    )
    assert r_bad.status_code == 200
    assert b"administrators only" in r_bad.data
    # Wrong admin password rejected
    r_wrong = client.post(
        "/admin/login",
        data={"email": "admin@test.com", "password": "WrongPassword"},
        follow_redirects=True,
    )
    assert b"Invalid administrator email or password" in r_wrong.data
    # Correct admin password accepted
    r_ok = client.post(
        "/admin/login",
        data={"email": "admin@test.com", "password": "AdminPass@123"},
        follow_redirects=True,
    )
    assert r_ok.status_code == 200
    assert b"Administrator sign-in successful" in r_ok.data


def test_owner_create_pg_and_admin_verify(app, client):
    _login(client, "owner@test.com", "OwnerPass@123")
    with app.app_context():
        dist = District.query.filter_by(name="Coimbatore").first()
        dist_id = dist.id

    resp = client.post(
        "/owner/pg/new",
        data={
            "name": "Upload Test PG",
            "district_id": dist_id,
            "area_name": "Peelamedu",
            "pincode": "641004",
            "category": "Men's",
            "full_address": "45 College Road, Peelamedu, Coimbatore",
            "security_deposit": 5000,
            "food_available": "y",
            "ac_available": "y",
            "furnished_status": "Furnished",
            "description": "Brand new clean PG listing submitted by owner during testing.",
            "init_room_type": "Double",
            "init_monthly_rent": 8000,
            "init_total_beds": 10,
            "init_available_beds": 6,
            "photos": (_make_png_bytes(), "room_photo.png"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200

    with app.app_context():
        pg = PGAccommodation.query.filter_by(name="Upload Test PG").first()
        assert pg is not None
        assert pg.verification_status == "Pending Verification"
        assert len(pg.images) == 1
        pg_id = pg.id

    # Admin verifies PG
    client.get("/logout")
    _login(client, "admin@test.com", "AdminPass@123")
    client.post(f"/admin/pg/{pg_id}/verify", data={"status": "Verified"}, follow_redirects=True)
    with app.app_context():
        pg = db.session.get(PGAccommodation, pg_id)
        assert pg.verification_status == "Verified"


def test_transactional_allotment_prevents_double_booking(app):
    with app.app_context():
        user1 = User.query.filter_by(email="resident@test.com").first()
        admin = User.query.filter_by(email="admin@test.com").first()
        pg = PGAccommodation.query.filter_by(slug="demo-pg-chennai").first()
        room = pg.rooms[0]
        assert room.availability.available_beds == 1

        req1 = AllotmentRequest(
            request_code=generate_request_code(),
            user_id=user1.id,
            pg_id=pg.id,
            room_id=room.id,
            move_in_date=date.today() + timedelta(days=5),
            duration_months=6,
            status="Pending",
        )
        req2 = AllotmentRequest(
            request_code=generate_request_code(),
            user_id=user1.id,
            pg_id=pg.id,
            room_id=room.id,
            move_in_date=date.today() + timedelta(days=6),
            duration_months=6,
            status="Pending",
        )
        db.session.add_all([req1, req2])
        db.session.commit()

        ok1, msg1 = process_allotment_decision(req1.id, "Approved", admin)
        assert ok1 is True
        assert room.availability.available_beds == 0

        # Second approval MUST fail because room is full
        ok2, msg2 = process_allotment_decision(req2.id, "Approved", admin)
        assert ok2 is False
        assert "no available beds" in msg2.lower()


def test_ml_prediction_pages_and_apis(app, client):
    with app.app_context():
        chennai = District.query.filter_by(name="Chennai").first()
        chennai_id = chennai.id

    # Page GETs
    assert client.get("/house-price-prediction").status_code == 200
    assert client.get("/pg-rent-prediction").status_code == 200

    # House price POST
    res_hp = client.post(
        "/house-price-prediction",
        data={
            "district_id": chennai_id,
            "locality": "Velachery",
            "property_type": "Apartment",
            "builtup_area": 1200,
            "bedrooms": 3,
            "bathrooms": 2,
            "property_age": 4,
            "parking": "Covered",
            "furnishing": "Semi-Furnished",
            "model_key": "random_forest",
        },
        follow_redirects=True,
    )
    assert res_hp.status_code == 200
    assert b"Estimated Residential Property Price" in res_hp.data

    # PG rent JSON API
    res_rp = client.post(
        "/api/predict/pg-rent",
        json={
            "district": "Chennai",
            "locality": "Velachery",
            "pg_category": "Men's",
            "room_type": "Double",
            "sharing_count": 2,
            "is_ac": True,
            "food_available": True,
            "attached_bathroom": True,
            "wifi": True,
            "laundry": True,
            "furnishing": "Furnished",
            "parking": True,
            "distance_km": 2.0,
            "model_key": "random_forest",
        },
    )
    assert res_rp.status_code == 200
    payload = res_rp.get_json()
    assert payload["predicted_rent"] > 3000
    assert "disclaimer" in payload


def test_contact_enquiry_saved(app, client):
    r = client.post(
        "/contact",
        data={
            "name": "Enquiry Tester",
            "email": "enquiry@test.com",
            "phone": "9876543210",
            "subject": "PG Listing Help",
            "message": "Testing contact form database persistence.",
        },
        follow_redirects=True,
    )
    assert r.status_code == 200
    assert b"enquiry has been saved" in r.data


def test_pg_detail_and_dashboards_render(app, client):
    assert client.get("/pg/demo-pg-chennai").status_code == 200
    assert client.get("/pgs").status_code == 200
    assert client.get("/login").status_code == 200
    assert client.get("/register").status_code == 200
    assert client.get("/register-owner").status_code == 200

    # Resident profile
    _login(client, "resident@test.com", "TestPass@123")
    assert client.get("/profile").status_code == 200
    client.get("/logout")

    # Owner pages
    _login(client, "owner@test.com", "OwnerPass@123")
    assert client.get("/owner/dashboard").status_code == 200
    assert client.get("/owner/pg/new").status_code == 200
    with app.app_context():
        pg_id = PGAccommodation.query.filter_by(slug="demo-pg-chennai").first().id
    assert client.get(f"/owner/pg/{pg_id}/manage").status_code == 200
    client.get("/logout")

    # Invalid image upload rejected safely
    _login(client, "owner@test.com", "OwnerPass@123")
    bad_upload = client.post(
        f"/owner/pg/{pg_id}/upload-images",
        data={"photos": (io.BytesIO(b"not an image"), "malware.php")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert bad_upload.status_code == 200
    assert b"Invalid file type" in bad_upload.data
