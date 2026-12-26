from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


# Association table for PG <-> Facilities
pg_facilities = db.Table(
    "pg_facilities",
    db.Column(
        "pg_id",
        db.Integer,
        db.ForeignKey("pg_accommodations.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    db.Column(
        "facility_id",
        db.Integer,
        db.ForeignKey("facilities.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Role(db.Model):
    __tablename__ = "roles"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(40), unique=True, nullable=False)
    description = db.Column(db.String(255))

    users = db.relationship("User", back_populates="role", lazy="dynamic")

    def __repr__(self):
        return f"<Role {self.name}>"


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    role_id = db.Column(db.Integer, db.ForeignKey("roles.id"), nullable=False, index=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20))
    password_hash = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    role = db.relationship("Role", back_populates="users")
    owner_profile = db.relationship(
        "PGOwner", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    allotment_requests = db.relationship(
        "AllotmentRequest",
        foreign_keys="AllotmentRequest.user_id",
        back_populates="user",
        lazy="dynamic",
    )
    notifications = db.relationship(
        "Notification",
        back_populates="user",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    @property
    def role_name(self) -> str:
        return self.role.name if self.role else "user"

    @property
    def is_admin(self) -> bool:
        return self.role_name == "admin"

    @property
    def is_owner(self) -> bool:
        return self.role_name == "owner"

    @property
    def unread_notifications_count(self) -> int:
        return self.notifications.filter_by(is_read=False).count()

    def __repr__(self):
        return f"<User {self.email} ({self.role_name})>"


class District(db.Model):
    __tablename__ = "districts"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False, index=True)
    slug = db.Column(db.String(100), unique=True, nullable=False, index=True)
    region = db.Column(db.String(60), nullable=False)
    tagline = db.Column(db.String(180))
    description = db.Column(db.Text)
    cover_image = db.Column(db.String(255))
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    areas = db.relationship(
        "Area", back_populates="district", cascade="all, delete-orphan", order_by="Area.name"
    )
    pg_accommodations = db.relationship("PGAccommodation", back_populates="district", lazy="dynamic")

    def __repr__(self):
        return f"<District {self.name}>"


class Area(db.Model):
    __tablename__ = "areas"
    __table_args__ = (db.UniqueConstraint("district_id", "name", name="uq_district_area"),)

    id = db.Column(db.Integer, primary_key=True)
    district_id = db.Column(
        db.Integer, db.ForeignKey("districts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name = db.Column(db.String(120), nullable=False, index=True)
    pincode = db.Column(db.String(10))
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    district = db.relationship("District", back_populates="areas")
    pg_accommodations = db.relationship("PGAccommodation", back_populates="area", lazy="dynamic")

    def __repr__(self):
        return f"<Area {self.name}>"


class PGOwner(db.Model):
    __tablename__ = "pg_owners"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    business_name = db.Column(db.String(160), nullable=False)
    contact_phone = db.Column(db.String(20), nullable=False)
    address = db.Column(db.String(255))
    id_proof_note = db.Column(db.String(120))
    verification_status = db.Column(db.String(30), nullable=False, default="Pending Verification")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    user = db.relationship("User", back_populates="owner_profile")
    accommodations = db.relationship(
        "PGAccommodation", back_populates="owner", lazy="dynamic", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<PGOwner {self.business_name}>"


class Facility(db.Model):
    __tablename__ = "facilities"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    icon_class = db.Column(db.String(60), nullable=False, default="bi-check-circle")
    category = db.Column(db.String(40), nullable=False, default="General")

    def __repr__(self):
        return f"<Facility {self.name}>"


class PGAccommodation(db.Model):
    __tablename__ = "pg_accommodations"

    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(
        db.Integer, db.ForeignKey("pg_owners.id", ondelete="CASCADE"), nullable=False, index=True
    )
    district_id = db.Column(db.Integer, db.ForeignKey("districts.id"), nullable=False, index=True)
    area_id = db.Column(db.Integer, db.ForeignKey("areas.id"), nullable=False, index=True)
    name = db.Column(db.String(180), nullable=False)
    slug = db.Column(db.String(220), unique=True, nullable=False, index=True)
    category = db.Column(db.String(30), nullable=False, index=True)  # Men's, Women's, Co-Living
    policy_notes = db.Column(db.String(255))
    full_address = db.Column(db.String(300), nullable=False)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    min_rent = db.Column(db.Integer, nullable=False, index=True)
    max_rent = db.Column(db.Integer, nullable=False)
    security_deposit = db.Column(db.Integer, nullable=False, default=0)
    food_available = db.Column(db.Boolean, nullable=False, default=True)
    food_details = db.Column(db.String(255))
    ac_available = db.Column(db.Boolean, nullable=False, default=False)
    furnished_status = db.Column(db.String(40), nullable=False, default="Furnished")
    description = db.Column(db.Text)
    rules = db.Column(db.Text)
    security_details = db.Column(db.String(255))
    verification_status = db.Column(
        db.String(30), nullable=False, default="Pending Verification", index=True
    )
    is_sample = db.Column(db.Boolean, nullable=False, default=False)
    is_featured = db.Column(db.Boolean, nullable=False, default=False)
    last_availability_update = db.Column(db.DateTime, nullable=False, default=utcnow)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    owner = db.relationship("PGOwner", back_populates="accommodations")
    district = db.relationship("District", back_populates="pg_accommodations")
    area = db.relationship("Area", back_populates="pg_accommodations")
    images = db.relationship(
        "PGImage",
        back_populates="pg",
        order_by="desc(PGImage.is_primary), PGImage.sort_order, PGImage.id",
        cascade="all, delete-orphan",
    )
    rooms = db.relationship(
        "Room",
        back_populates="pg",
        order_by="Room.sharing_count",
        cascade="all, delete-orphan",
    )
    facilities = db.relationship(
        "Facility",
        secondary=pg_facilities,
        lazy="subquery",
        backref=db.backref("pgs", lazy="dynamic"),
    )
    reviews = db.relationship(
        "Review",
        back_populates="pg",
        order_by="desc(Review.created_at)",
        cascade="all, delete-orphan",
    )
    allotment_requests = db.relationship(
        "AllotmentRequest", back_populates="pg", lazy="dynamic", cascade="all, delete-orphan"
    )

    @property
    def primary_image_url(self) -> str:
        if self.images:
            return self.images[0].image_url
        return "/static/images/pg-fallback.svg"

    @property
    def total_available_beds(self) -> int:
        total = 0
        for r in self.rooms:
            if r.availability:
                total += max(0, r.availability.available_beds)
            else:
                total += max(0, r.total_beds - r.occupied_beds)
        return total

    @property
    def total_beds_capacity(self) -> int:
        return sum(r.total_beds for r in self.rooms)

    @property
    def available_room_types(self) -> list:
        return [r.room_type for r in self.rooms]

    @property
    def facility_names(self) -> set:
        return {f.name for f in self.facilities}

    @property
    def average_rating(self) -> float:
        if not self.reviews:
            return 0.0
        return round(sum(rv.rating for rv in self.reviews) / len(self.reviews), 1)

    @property
    def is_verified(self) -> bool:
        return self.verification_status == "Verified"

    def sync_rent_bounds(self) -> None:
        if self.rooms:
            rents = [r.monthly_rent for r in self.rooms]
            self.min_rent = min(rents)
            self.max_rent = max(rents)

    def __repr__(self):
        return f"<PG {self.name}>"


class PGImage(db.Model):
    __tablename__ = "pg_images"

    id = db.Column(db.Integer, primary_key=True)
    pg_id = db.Column(
        db.Integer,
        db.ForeignKey("pg_accommodations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    image_path = db.Column(db.String(255), nullable=False)
    image_type = db.Column(db.String(30), nullable=False, default="other")
    caption = db.Column(db.String(160))
    is_primary = db.Column(db.Boolean, nullable=False, default=False)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    uploaded_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    pg = db.relationship("PGAccommodation", back_populates="images")

    @property
    def image_url(self) -> str:
        p = self.image_path.replace("\\", "/")
        if p.startswith("http://") or p.startswith("https://") or p.startswith("/"):
            return p
        if p.startswith("uploads/"):
            return "/" + p
        return "/static/" + p.lstrip("/")


class Room(db.Model):
    __tablename__ = "rooms"

    id = db.Column(db.Integer, primary_key=True)
    pg_id = db.Column(
        db.Integer,
        db.ForeignKey("pg_accommodations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    room_type = db.Column(db.String(40), nullable=False, index=True)
    sharing_count = db.Column(db.Integer, nullable=False)
    monthly_rent = db.Column(db.Integer, nullable=False, index=True)
    is_ac = db.Column(db.Boolean, nullable=False, default=False)
    attached_bathroom = db.Column(db.Boolean, nullable=False, default=True)
    total_beds = db.Column(db.Integer, nullable=False)
    occupied_beds = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    pg = db.relationship("PGAccommodation", back_populates="rooms")
    availability = db.relationship(
        "Availability", back_populates="room", uselist=False, cascade="all, delete-orphan"
    )
    allotment_requests = db.relationship(
        "AllotmentRequest", back_populates="room", lazy="dynamic", cascade="all, delete-orphan"
    )

    @property
    def available_beds(self) -> int:
        if self.availability:
            return max(0, self.availability.available_beds)
        return max(0, self.total_beds - self.occupied_beds)


class Availability(db.Model):
    __tablename__ = "availability"

    id = db.Column(db.Integer, primary_key=True)
    room_id = db.Column(
        db.Integer,
        db.ForeignKey("rooms.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    total_beds = db.Column(db.Integer, nullable=False)
    available_beds = db.Column(db.Integer, nullable=False, index=True)
    last_updated_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))

    room = db.relationship("Room", back_populates="availability")
    updated_by = db.relationship("User")


class AllotmentRequest(db.Model):
    __tablename__ = "allotment_requests"

    id = db.Column(db.Integer, primary_key=True)
    request_code = db.Column(db.String(30), unique=True, nullable=False)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    pg_id = db.Column(
        db.Integer,
        db.ForeignKey("pg_accommodations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    room_id = db.Column(
        db.Integer, db.ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False, index=True
    )
    move_in_date = db.Column(db.Date, nullable=False)
    duration_months = db.Column(db.Integer, nullable=False, default=6)
    message = db.Column(db.Text)
    status = db.Column(db.String(25), nullable=False, default="Pending", index=True)
    decision_note = db.Column(db.String(255))
    decided_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    decided_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    user = db.relationship("User", foreign_keys=[user_id], back_populates="allotment_requests")
    decided_by = db.relationship("User", foreign_keys=[decided_by_id])
    pg = db.relationship("PGAccommodation", back_populates="allotment_requests")
    room = db.relationship("Room", back_populates="allotment_requests")


class HousePricePrediction(db.Model):
    __tablename__ = "house_price_predictions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), index=True)
    district_id = db.Column(db.Integer, db.ForeignKey("districts.id"), nullable=False, index=True)
    locality = db.Column(db.String(120), nullable=False)
    property_type = db.Column(db.String(60), nullable=False)
    builtup_area = db.Column(db.Integer, nullable=False)
    bedrooms = db.Column(db.Integer, nullable=False)
    bathrooms = db.Column(db.Integer, nullable=False)
    property_age = db.Column(db.Integer, nullable=False)
    parking = db.Column(db.String(20), nullable=False)
    furnishing = db.Column(db.String(40), nullable=False)
    model_used = db.Column(db.String(60), nullable=False)
    predicted_price = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User")
    district = db.relationship("District")


class PGRentPrediction(db.Model):
    __tablename__ = "pg_rent_predictions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), index=True)
    district_id = db.Column(db.Integer, db.ForeignKey("districts.id"), nullable=False, index=True)
    locality = db.Column(db.String(120), nullable=False)
    pg_category = db.Column(db.String(30), nullable=False)
    room_type = db.Column(db.String(40), nullable=False)
    sharing_count = db.Column(db.Integer, nullable=False)
    is_ac = db.Column(db.Boolean, nullable=False, default=False)
    food_available = db.Column(db.Boolean, nullable=False, default=True)
    attached_bathroom = db.Column(db.Boolean, nullable=False, default=True)
    wifi = db.Column(db.Boolean, nullable=False, default=True)
    laundry = db.Column(db.Boolean, nullable=False, default=False)
    furnishing = db.Column(db.String(40), nullable=False)
    parking = db.Column(db.Boolean, nullable=False, default=False)
    distance_km = db.Column(db.Float, nullable=False, default=2.0)
    model_used = db.Column(db.String(60), nullable=False)
    predicted_rent = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User")
    district = db.relationship("District")


class Review(db.Model):
    __tablename__ = "reviews"

    id = db.Column(db.Integer, primary_key=True)
    pg_id = db.Column(
        db.Integer,
        db.ForeignKey("pg_accommodations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    reviewer_name = db.Column(db.String(120), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text, nullable=False)
    is_sample = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    pg = db.relationship("PGAccommodation", back_populates="reviews")
    user = db.relationship("User")


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title = db.Column(db.String(140), nullable=False)
    message = db.Column(db.String(400), nullable=False)
    category = db.Column(db.String(30), nullable=False, default="info")
    is_read = db.Column(db.Boolean, nullable=False, default=False, index=True)
    link = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="notifications")


class Enquiry(db.Model):
    __tablename__ = "enquiries"

    id = db.Column(db.Integer, primary_key=True)
    pg_id = db.Column(
        db.Integer, db.ForeignKey("pg_accommodations.id", ondelete="SET NULL"), index=True
    )
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), nullable=False)
    phone = db.Column(db.String(20))
    subject = db.Column(db.String(160), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(25), nullable=False, default="New", index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    pg = db.relationship("PGAccommodation")
    user = db.relationship("User")
