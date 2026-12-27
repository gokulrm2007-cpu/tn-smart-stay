# -*- coding: utf-8 -*-
"""
Database Seeder for TN Smart Stay
---------------------------------
Creates:
- 3 roles (user, owner, admin)
- Configurable Admin, Demo Owner, and Demo User accounts (credentials from .env)
- 16 standard PG facilities
- All 38 Tamil Nadu districts + realistic areas/localities
- 12 clearly labelled demonstration PG listings per district (456 total PGs!)
  spanning Men's PG, Women's PG, and Co-Living PG
- 3–4 room types per PG with synced Availability rows
- 5–6 curated local accommodation photos per PG
- Sample reviews clearly marked is_sample=True
- Sample allotment requests & welcome notifications
"""

import os
import random
from datetime import date, datetime, timedelta, timezone

from app import create_app
from app.extensions import db
from app.models import (
    AllotmentRequest,
    Area,
    Availability,
    District,
    Facility,
    Notification,
    PGAccommodation,
    PGImage,
    PGOwner,
    Review,
    Role,
    Room,
    User,
)
from app.services.helpers import generate_request_code, slugify
from app.services.tn_data import FACILITIES_SEED, TN_DISTRICTS

PG_NAME_PREFIXES = {
    "Men's": [
        "Sri Murugan", "Green Park", "Royal Crest", "Metro Hub",
        "Kaveri Residency", "TechLine", "Bharathi", "Silver Oak",
        "Velan Men's", "Sunrise", "Golden Gate", "Pioneer",
    ],
    "Women's": [
        "Anandha", "Pearl Nest", "Saffron Blossom", "Teal Haven",
        "Lotus Park", "SafeStay", "Meenakshi", "Grace Garden",
        "Harmony", "Priya Residency", "Emerald", "Serene Homes",
    ],
    "Co-Living": [
        "Nexus Co-Live", "Urban Canopy", "Bayview Hub", "Vertex",
        "Commons Nest", "Horizon", "Elevate", "Oakwood",
        "Aura Living", "Civic Square", "Terra Hub", "Driftwood",
    ],
}

PG_NAME_SUFFIXES = {
    "Men's": ["Men's PG", "Gents Hostel", "Executive Men's Stay", "Men's Residency"],
    "Women's": ["Women's PG", "Ladies Hostel", "Women's Residency", "Safe Ladies Stay"],
    "Co-Living": ["Co-Living Space", "Co-Live Studios", "Smart Co-Living", "Community Stay"],
}

DEMO_REVIEWERS = [
    "Karthik S. (Sample)", "Priya M. (Sample)", "Arjun R. (Sample)",
    "Divya K. (Sample)", "Vignesh N. (Sample)", "Ananya P. (Sample)",
    "Suresh B. (Sample)", "Keerthana V. (Sample)", "Rohan D. (Sample)",
    "Meera T. (Sample)",
]

DEMO_COMMENTS = [
    "Very clean rooms, reliable Wi-Fi, and friendly housekeeping. Good value for the locality. (Sample review for demo display.)",
    "Conveniently located near bus stops and eateries. Water heater and power backup worked reliably during our demo check.",
    "Bright, well-ventilated spaces and timely meal service. Confirm latest room availability with the owner before visiting.",
    "Neat attached bathroom and quiet study corners. Great option for students and IT commuters seeking affordable stays.",
    "Well-organized accommodation with clear rules and good security lighting. Sample listing for demonstration purposes.",
]

BASE_IMAGES = {
    "Men's": "images/pg/ext-mens.jpg",
    "Women's": "images/pg/ext-womens.jpg",
    "Co-Living": "images/pg/ext-coliving.jpg",
}


def _photo_gallery(category: str, rng: random.Random) -> list[tuple[str, str, str]]:
    """Return 5–6 relevant local photo entries: (path, type, caption)."""
    extras = []
    static_pg_dir = os.path.join(os.path.dirname(__file__), "app", "static", "images", "pg")
    candidates = [
        ("images/pg/room-single.jpg", "bedroom", "Single Occupancy AC Room"),
        ("images/pg/room-double.jpg", "bedroom", "Double Sharing Furnished Room"),
        ("images/pg/bath-modern.jpg", "bathroom", "Clean Attached Bathroom"),
        ("images/pg/dining-hall.jpg", "dining", "Hygienic Dining & Mess Hall"),
        ("images/hero-tn-stay.jpg", "building", "Residence Courtyard & Facade"),
    ]
    triple_path = os.path.join(static_pg_dir, "room-triple.jpg")
    if os.path.exists(triple_path):
        candidates.append(("images/pg/room-triple.jpg", "bedroom", "Triple Sharing Spacious Room"))
    lounge_path = os.path.join(static_pg_dir, "facility-lounge.jpg")
    if os.path.exists(lounge_path):
        candidates.append(("images/pg/facility-lounge.jpg", "facility", "Study & Co-Working Lounge"))

    primary = (BASE_IMAGES[category], "building", f"{category} PG Exterior View")
    rng.shuffle(candidates)
    extras = candidates[:5]
    return [primary] + extras


def seed_all(pgs_per_district: int = 12, force: bool = False):
    app = create_app()
    with app.app_context():
        db.create_all()

        # 1. Roles
        roles = {}
        for name, desc in [
            ("user", "Regular resident/student/professional user"),
            ("owner", "PG property owner"),
            ("admin", "Platform administrator"),
        ]:
            r = Role.query.filter_by(name=name).first()
            if not r:
                r = Role(name=name, description=desc)
                db.session.add(r)
            roles[name] = r
        db.session.commit()

        # 2. Default accounts (configurable via .env)
        admin_email = os.environ.get("ADMIN_EMAIL", "admin@tnsmartstay.example").lower()
        admin_pwd = os.environ.get("ADMIN_PASSWORD", "ChangeMe@Admin2026")
        owner_email = os.environ.get("DEMO_OWNER_EMAIL", "owner@tnsmartstay.example").lower()
        owner_pwd = os.environ.get("DEMO_OWNER_PASSWORD", "ChangeMe@Owner2026")
        user_email = os.environ.get("DEMO_USER_EMAIL", "user@tnsmartstay.example").lower()
        user_pwd = os.environ.get("DEMO_USER_PASSWORD", "ChangeMe@User2026")

        admin_user = User.query.filter_by(email=admin_email).first()
        if not admin_user:
            admin_user = User(
                role_id=roles["admin"].id,
                full_name="Platform Administrator",
                email=admin_email,
                phone="044-0000-0001",
            )
            admin_user.set_password(admin_pwd)
            db.session.add(admin_user)

        demo_owner_user = User.query.filter_by(email=owner_email).first()
        if not demo_owner_user:
            demo_owner_user = User(
                role_id=roles["owner"].id,
                full_name="Demo PG Operator",
                email=owner_email,
                phone="044-0000-0002",
            )
            demo_owner_user.set_password(owner_pwd)
            db.session.add(demo_owner_user)

        demo_user = User.query.filter_by(email=user_email).first()
        if not demo_user:
            demo_user = User(
                role_id=roles["user"].id,
                full_name="Demo Resident User",
                email=user_email,
                phone="044-0000-0003",
            )
            demo_user.set_password(user_pwd)
            db.session.add(demo_user)

        db.session.commit()

        # Owner profiles for demo listings (explicitly fictional)
        owner_profiles = []
        primary_owner = PGOwner.query.filter_by(user_id=demo_owner_user.id).first()
        if not primary_owner:
            primary_owner = PGOwner(
                user_id=demo_owner_user.id,
                business_name="TN Smart Stay Demo Properties (Sample Operator)",
                contact_phone="044-0000-0002",
                address="Demonstration Office, Chennai, Tamil Nadu (Fictional Demo Record)",
                id_proof_note="DEMO-ONLY",
                verification_status="Verified",
            )
            db.session.add(primary_owner)
            db.session.commit()
        owner_profiles.append(primary_owner)

        # 3. Facilities
        fac_map = {}
        for fname, icon_cls, cat in FACILITIES_SEED:
            fac = Facility.query.filter_by(name=fname).first()
            if not fac:
                fac = Facility(name=fname, icon_class=icon_cls, category=cat)
                db.session.add(fac)
            fac_map[fname] = fac
        db.session.commit()
        all_facs = list(fac_map.values())

        # 4. All 38 Tamil Nadu Districts & Areas
        district_objs = {}
        area_objs = {}
        for d in TN_DISTRICTS:
            slug = slugify(d["name"])
            dist = District.query.filter_by(name=d["name"]).first()
            if not dist:
                dist = District(
                    name=d["name"],
                    slug=slug,
                    region=d["region"],
                    tagline=d["tagline"],
                    description=d["description"],
                    cover_image=f"/static/images/districts/{slug}.jpg",
                    latitude=d["lat"],
                    longitude=d["lng"],
                )
                db.session.add(dist)
                db.session.flush()
            else:
                dist.cover_image = f"/static/images/districts/{slug}.jpg"
            district_objs[d["name"]] = dist
            area_objs[d["name"]] = []
            for aname, pincode in d["areas"]:
                area = Area.query.filter_by(district_id=dist.id, name=aname).first()
                if not area:
                    area = Area(district_id=dist.id, name=aname, pincode=pincode)
                    db.session.add(area)
                    db.session.flush()
                area_objs[d["name"]].append(area)
        db.session.commit()

        # 5. Seed sample PGs covering EVERY locality/area across all 38 districts
        #    (at least pgs_per_district per district, and at least 1 PG per area!)
        rng = random.Random(2026)
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        categories_cycle = ["Men's", "Women's", "Co-Living"]
        total_created = 0

        for d_idx, d in enumerate(TN_DISTRICTS):
            dist = district_objs[d["name"]]
            d_areas = area_objs[d["name"]]
            tier = d["tier"]

            existing_in_dist = PGAccommodation.query.filter_by(district_id=dist.id).count()
            areas_with_pg = {
                row[0]
                for row in db.session.query(PGAccommodation.area_id)
                .filter_by(district_id=dist.id)
                .distinct()
                .all()
            }
            missing_areas = [a for a in d_areas if a.id not in areas_with_pg]
            target_total = max(pgs_per_district, len(d_areas))
            to_create = max(len(missing_areas), target_total - existing_in_dist)

            if to_create <= 0 and not force:
                continue

            for i in range(to_create):
                cat = categories_cycle[(i + d_idx) % 3]
                if i < len(missing_areas):
                    area = missing_areas[i]
                else:
                    area = d_areas[i % len(d_areas)]
                idx_num = existing_in_dist + i + 1
                prefix = PG_NAME_PREFIXES[cat][(idx_num + d_idx) % len(PG_NAME_PREFIXES[cat])]
                suffix = PG_NAME_SUFFIXES[cat][idx_num % len(PG_NAME_SUFFIXES[cat])]
                pg_name = f"{prefix} {suffix} – {area.name}"
                base_slug = slugify(f"{pg_name} {dist.name} demo-{idx_num}")
                # Ensure unique slug
                slug = base_slug
                ctr = 1
                while PGAccommodation.query.filter_by(slug=slug).first() is not None:
                    slug = f"{base_slug}-{ctr}"
                    ctr += 1

                ac_avail = (i % 3 != 0)
                food_avail = (i % 4 != 0)
                furnished = "Furnished" if i % 5 != 0 else "Semi-Furnished"
                status = "Verified" if i < 9 else "Pending Verification"
                featured = (i < 2 and d["name"] in ("Chennai", "Coimbatore", "Madurai", "Tiruchirappalli", "Vellore", "Salem", "The Nilgiris", "Kanniyakumari", "Thanjavur"))

                base_double = int(round((5600 * (0.58 + 0.58 * tier)) / 100) * 100)
                base_double += (400 if cat == "Co-Living" else 0) + (200 if cat == "Women's" else 0)
                if food_avail:
                    base_double += 1200

                room_specs = [
                    ("Single", 1, int(round(base_double * 1.48 / 100) * 100), ac_avail, True, rng.randint(4, 10)),
                    ("Double", 2, base_double, ac_avail, True, rng.randint(8, 16)),
                    ("Triple", 3, int(round(base_double * 0.78 / 100) * 100), False, (i % 2 == 0), rng.randint(9, 18)),
                ]
                if i % 2 == 0:
                    room_specs.append(
                        ("Four Sharing", 4, int(round(base_double * 0.64 / 100) * 100), False, False, rng.randint(8, 16))
                    )

                rents = [rs[2] for rs in room_specs]
                policy = (
                    "Students & working professionals welcome; separate floors maintained. Visitors allowed in lounge till 8:00 PM."
                    if cat == "Co-Living"
                    else f"Dedicated {cat} accommodation only. Valid ID proof required at check-in."
                )

                updated_at = now - timedelta(days=rng.randint(0, 14), hours=rng.randint(1, 20))
                lat_jitter = rng.uniform(-0.045, 0.045)
                lng_jitter = rng.uniform(-0.045, 0.045)

                pg = PGAccommodation(
                    owner_id=owner_profiles[0].id,
                    district_id=dist.id,
                    area_id=area.id,
                    name=pg_name,
                    slug=slug,
                    category=cat,
                    policy_notes=policy,
                    full_address=f"No. {12 + i * 7}, Demo Main Road, {area.name}, {dist.name} – {area.pincode or '600001'}, Tamil Nadu (Sample Address)",
                    latitude=round(d["lat"] + lat_jitter, 6),
                    longitude=round(d["lng"] + lng_jitter, 6),
                    min_rent=min(rents),
                    max_rent=max(rents),
                    security_deposit=min(rents),
                    food_available=food_avail,
                    food_details="Homely South Indian veg/non-veg meals (breakfast & dinner; lunch optional)." if food_avail else "Self-cooking / nearby dining options available.",
                    ac_available=ac_avail,
                    furnished_status=furnished,
                    description=(
                        f"Clean, well-maintained {cat} demonstration listing located in {area.name}, {dist.name}. "
                        f"Features bright rooms, high-speed internet connectivity, reliable water supply, and convenient access to colleges, bus routes, and workplaces. "
                        f"Note: This is a clearly labelled sample listing created for platform demonstration."
                    ),
                    rules=(
                        "1. Valid government photo ID required at admission.\n"
                        "2. Quiet hours from 10:30 PM to 6:00 AM.\n"
                        "3. Smoking and alcohol strictly prohibited inside premises.\n"
                        "4. One month prior notice required before vacating.\n"
                        "5. Guests permitted only in designated reception/common areas."
                    ),
                    security_details="24x7 CCTV cameras, secure gated access, resident caretaker, and well-lit corridors.",
                    verification_status=status,
                    is_sample=True,
                    is_featured=featured,
                    last_availability_update=updated_at,
                    created_at=now - timedelta(days=rng.randint(2, 90)),
                )

                chosen_facs = set()
                for must in ("High-Speed Wi-Fi", "24x7 CCTV Surveillance", "RO Drinking Water", "Hot Water / Geyser"):
                    if must in fac_map:
                        chosen_facs.add(fac_map[must])
                if food_avail and "Homely Food / Mess" in fac_map:
                    chosen_facs.add(fac_map["Homely Food / Mess"])
                if ac_avail and "Air Conditioning" in fac_map:
                    chosen_facs.add(fac_map["Air Conditioning"])
                if cat == "Women's" and "Biometric / Security Guard" in fac_map:
                    chosen_facs.add(fac_map["Biometric / Security Guard"])
                extra_pool = [f for f in all_facs if f not in chosen_facs]
                chosen_facs.update(rng.sample(extra_pool, k=min(4, len(extra_pool))))
                pg.facilities = list(chosen_facs)

                db.session.add(pg)
                db.session.flush()

                # Gallery (6 photos per PG)
                for order_idx, (img_path, img_type, caption) in enumerate(_photo_gallery(cat, rng)):
                    db.session.add(
                        PGImage(
                            pg_id=pg.id,
                            image_path=img_path,
                            image_type=img_type,
                            caption=caption,
                            is_primary=(order_idx == 0),
                            sort_order=order_idx,
                            uploaded_by_id=demo_owner_user.id,
                        )
                    )

                # Rooms & synced availability
                for r_type, share_cnt, rent, r_ac, r_bath, total_beds in room_specs:
                    avail_beds = rng.randint(1, max(1, min(6, total_beds // 2)))
                    if i == 11 and r_type == "Single":
                        avail_beds = 0  # realistic full-capacity example
                    occupied = total_beds - avail_beds
                    room = Room(
                        pg_id=pg.id,
                        room_type=r_type,
                        sharing_count=share_cnt,
                        monthly_rent=rent,
                        is_ac=r_ac,
                        attached_bathroom=r_bath,
                        total_beds=total_beds,
                        occupied_beds=occupied,
                    )
                    db.session.add(room)
                    db.session.flush()
                    db.session.add(
                        Availability(
                            room_id=room.id,
                            total_beds=total_beds,
                            available_beds=avail_beds,
                            last_updated_at=updated_at,
                            updated_by_id=demo_owner_user.id,
                        )
                    )

                # Sample reviews (explicitly marked is_sample=True)
                for _ in range(rng.randint(1, 2)):
                    db.session.add(
                        Review(
                            pg_id=pg.id,
                            reviewer_name=rng.choice(DEMO_REVIEWERS),
                            rating=rng.choice([4, 5, 4, 5, 3]),
                            comment=rng.choice(DEMO_COMMENTS),
                            is_sample=True,
                        )
                    )
                total_created += 1

            db.session.commit()

        # 6. Seed 2 sample allotment requests for demo user
        if AllotmentRequest.query.count() == 0:
            sample_pg = PGAccommodation.query.filter_by(verification_status="Verified").first()
            if sample_pg and sample_pg.rooms:
                req = AllotmentRequest(
                    request_code=generate_request_code(),
                    user_id=demo_user.id,
                    pg_id=sample_pg.id,
                    room_id=sample_pg.rooms[0].id,
                    move_in_date=date.today() + timedelta(days=7),
                    duration_months=6,
                    message="Looking for a calm furnished room near transit. (Demo request)",
                    status="Pending",
                )
                db.session.add(req)
                db.session.add(
                    Notification(
                        user_id=demo_user.id,
                        title="Welcome to TN Smart Stay!",
                        message="Browse 450+ demonstration PG listings across all 38 districts of Tamil Nadu.",
                        category="success",
                        link="/districts",
                    )
                )
                db.session.commit()

        print(
            f"Seed complete! Districts: {District.query.count()}, Areas: {Area.query.count()}, "
            f"PGs: {PGAccommodation.query.count()} (+{total_created} new), Rooms: {Room.query.count()}, "
            f"Images: {PGImage.query.count()}, Reviews: {Review.query.count()}."
        )


if __name__ == "__main__":
    seed_all()
