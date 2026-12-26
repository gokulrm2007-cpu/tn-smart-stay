from datetime import date
from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, MultipleFileField, FileField
from wtforms import (
    BooleanField,
    DateField,
    FloatField,
    IntegerField,
    PasswordField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import (
    DataRequired,
    Email,
    EqualTo,
    Length,
    NumberRange,
    Optional,
    ValidationError,
)


class LoginForm(FlaskForm):
    email = StringField("Email Address", validators=[DataRequired(), Email(), Length(max=160)])
    password = PasswordField("Password", validators=[DataRequired()])
    remember_me = BooleanField("Keep me signed in")
    submit = SubmitField("Sign In")


class RegisterUserForm(FlaskForm):
    full_name = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("Email Address", validators=[DataRequired(), Email(), Length(max=160)])
    phone = StringField("Mobile Number", validators=[DataRequired(), Length(min=8, max=20)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=6, max=100)])
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match.")],
    )
    submit = SubmitField("Create Account")


class RegisterOwnerForm(RegisterUserForm):
    business_name = StringField(
        "PG / Residence Business Name", validators=[DataRequired(), Length(min=2, max=160)]
    )
    address = StringField("Business Address", validators=[DataRequired(), Length(min=5, max=255)])
    id_proof_note = StringField(
        "Verification Note (Optional)",
        validators=[Optional(), Length(max=120)],
    )
    submit = SubmitField("Register as PG Owner")


class PGForm(FlaskForm):
    name = StringField("PG Name", validators=[DataRequired(), Length(min=3, max=180)])
    district_id = SelectField("District", coerce=int, validators=[DataRequired()])
    area_name = StringField("Locality / Area", validators=[DataRequired(), Length(min=2, max=120)])
    pincode = StringField("Pincode", validators=[Optional(), Length(max=10)])
    category = SelectField(
        "PG Category",
        choices=[("Men's", "Men's PG"), ("Women's", "Women's PG"), ("Co-Living", "Co-Living PG")],
        validators=[DataRequired()],
    )
    policy_notes = StringField(
        "Accommodation Policy (e.g., Students & working professionals, guest rules)",
        validators=[Optional(), Length(max=255)],
    )
    full_address = StringField("Full Street Address", validators=[DataRequired(), Length(min=8, max=300)])
    latitude = FloatField("Latitude (optional)", validators=[Optional(), NumberRange(min=7.5, max=14.0)])
    longitude = FloatField("Longitude (optional)", validators=[Optional(), NumberRange(min=76.0, max=81.0)])
    security_deposit = IntegerField("Security Deposit (₹)", validators=[Optional(), NumberRange(min=0, max=200000)], default=5000)
    food_available = BooleanField("Food / Mess Available", default=True)
    food_details = StringField(
        "Food Details (e.g., South Indian veg/non-veg, 3 meals)",
        validators=[Optional(), Length(max=255)],
    )
    ac_available = BooleanField("AC Rooms Available", default=False)
    furnished_status = SelectField(
        "Furnishing Status",
        choices=[
            ("Furnished", "Furnished"),
            ("Semi-Furnished", "Semi-Furnished"),
            ("Unfurnished", "Unfurnished"),
        ],
        validators=[DataRequired()],
    )
    description = TextAreaField("Property Description", validators=[DataRequired(), Length(min=20, max=2000)])
    rules = TextAreaField("Rules & Regulations", validators=[Optional(), Length(max=1500)])
    security_details = StringField(
        "Security Details (e.g., CCTV, biometric entry, warden)",
        validators=[Optional(), Length(max=255)],
    )
    photos = MultipleFileField(
        "Upload Photos (PNG, JPG, WEBP)",
        validators=[FileAllowed(["jpg", "jpeg", "png", "webp"], "Images only (JPG, PNG, WEBP).")],
    )
    submit = SubmitField("Save PG Listing")


class RoomForm(FlaskForm):
    room_type = SelectField(
        "Room Type",
        choices=[
            ("Single", "Single Occupancy"),
            ("Double", "Double Sharing"),
            ("Triple", "Triple Sharing"),
            ("Four Sharing", "Four Sharing"),
        ],
        validators=[DataRequired()],
    )
    monthly_rent = IntegerField(
        "Monthly Rent per Bed (₹)", validators=[DataRequired(), NumberRange(min=1500, max=100000)]
    )
    is_ac = BooleanField("AC Room")
    attached_bathroom = BooleanField("Attached Bathroom", default=True)
    total_beds = IntegerField("Total Beds", validators=[DataRequired(), NumberRange(min=1, max=200)])
    available_beds = IntegerField("Available Beds", validators=[DataRequired(), NumberRange(min=0, max=200)])
    submit = SubmitField("Save Room")

    def validate_available_beds(self, field):
        if self.total_beds.data is not None and field.data > self.total_beds.data:
            raise ValidationError("Available beds cannot exceed total beds.")


class AllotmentRequestForm(FlaskForm):
    room_id = SelectField("Select Room Type", coerce=int, validators=[DataRequired()])
    move_in_date = DateField("Preferred Move-in Date", default=date.today, validators=[DataRequired()])
    duration_months = IntegerField(
        "Stay Duration (Months)", validators=[DataRequired(), NumberRange(min=1, max=36)], default=6
    )
    message = TextAreaField("Message to PG Owner (optional)", validators=[Optional(), Length(max=600)])
    submit = SubmitField("Submit Allotment Request")


class ReviewForm(FlaskForm):
    rating = SelectField(
        "Rating",
        coerce=int,
        choices=[(5, "5 – Excellent"), (4, "4 – Very Good"), (3, "3 – Good"), (2, "2 – Fair"), (1, "1 – Needs Work")],
        validators=[DataRequired()],
    )
    comment = TextAreaField("Your Review", validators=[DataRequired(), Length(min=10, max=800)])
    submit = SubmitField("Post Review")


class EnquiryForm(FlaskForm):
    name = StringField("Your Name", validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("Email Address", validators=[DataRequired(), Email(), Length(max=160)])
    phone = StringField("Phone Number", validators=[Optional(), Length(min=8, max=20)])
    subject = StringField("Subject", validators=[DataRequired(), Length(min=3, max=160)])
    message = TextAreaField("Message", validators=[DataRequired(), Length(min=10, max=1500)])
    submit = SubmitField("Send Enquiry")


class HousePredictionForm(FlaskForm):
    district_id = SelectField("District", coerce=int, validators=[DataRequired()])
    locality = StringField("Locality / Area", validators=[DataRequired(), Length(min=2, max=120)])
    property_type = SelectField(
        "Property Type",
        choices=[
            ("Apartment", "Apartment / Flat"),
            ("Independent House", "Independent House"),
            ("Villa", "Villa"),
            ("Row House", "Row House"),
            ("Residential Plot + Build", "Compact House / Duplex"),
        ],
        validators=[DataRequired()],
    )
    builtup_area = IntegerField(
        "Built-up Area (sq.ft.)", validators=[DataRequired(), NumberRange(min=300, max=15000)], default=1250
    )
    bedrooms = IntegerField("Bedrooms (BHK)", validators=[DataRequired(), NumberRange(min=1, max=10)], default=3)
    bathrooms = IntegerField("Bathrooms", validators=[DataRequired(), NumberRange(min=1, max=10)], default=2)
    property_age = IntegerField("Property Age (Years)", validators=[DataRequired(), NumberRange(min=0, max=80)], default=5)
    parking = SelectField(
        "Parking Availability",
        choices=[("Covered", "Covered Parking"), ("Open", "Open Parking"), ("None", "No Dedicated Parking")],
        validators=[DataRequired()],
    )
    furnishing = SelectField(
        "Furnishing Status",
        choices=[
            ("Furnished", "Fully Furnished"),
            ("Semi-Furnished", "Semi-Furnished"),
            ("Unfurnished", "Unfurnished"),
        ],
        validators=[DataRequired()],
    )
    model_key = SelectField(
        "Regression Model",
        choices=[
            ("linear_regression", "Linear Regression (Best R² on demo data)"),
            ("random_forest", "Random Forest Regressor"),
            ("decision_tree", "Decision Tree Regressor"),
        ],
        validators=[DataRequired()],
    )
    submit = SubmitField("Predict House Price")


class PGRentPredictionForm(FlaskForm):
    district_id = SelectField("District", coerce=int, validators=[DataRequired()])
    locality = StringField("Locality / Area", validators=[DataRequired(), Length(min=2, max=120)])
    pg_category = SelectField(
        "PG Category",
        choices=[("Men's", "Men's PG"), ("Women's", "Women's PG"), ("Co-Living", "Co-Living PG")],
        validators=[DataRequired()],
    )
    room_type = SelectField(
        "Room Type",
        choices=[
            ("Single", "Single Occupancy"),
            ("Double", "Double Sharing"),
            ("Triple", "Triple Sharing"),
            ("Four Sharing", "Four Sharing"),
        ],
        validators=[DataRequired()],
    )
    sharing_count = SelectField(
        "Sharing Count",
        coerce=int,
        choices=[(1, "1 (Single)"), (2, "2 Sharing"), (3, "3 Sharing"), (4, "4 Sharing")],
        validators=[DataRequired()],
    )
    is_ac = BooleanField("AC Room", default=True)
    food_available = BooleanField("Food / Mess Included", default=True)
    attached_bathroom = BooleanField("Attached Bathroom", default=True)
    wifi = BooleanField("High-Speed Wi-Fi", default=True)
    laundry = BooleanField("Laundry / Washing Machine", default=False)
    furnishing = SelectField(
        "Furnishing Status",
        choices=[
            ("Furnished", "Fully Furnished"),
            ("Semi-Furnished", "Semi-Furnished"),
            ("Unfurnished", "Unfurnished"),
        ],
        validators=[DataRequired()],
    )
    parking = BooleanField("Two-Wheeler / Car Parking", default=True)
    distance_km = FloatField(
        "Distance to College / Workplace (km)",
        validators=[DataRequired(), NumberRange(min=0.2, max=40.0)],
        default=2.5,
    )
    model_key = SelectField(
        "Regression Model",
        choices=[
            ("linear_regression", "Linear Regression (Best R² on demo data)"),
            ("random_forest", "Random Forest Regressor"),
            ("decision_tree", "Decision Tree Regressor"),
        ],
        validators=[DataRequired()],
    )
    submit = SubmitField("Predict Monthly PG Rent")


class DistrictAdminForm(FlaskForm):
    name = StringField("District Name", validators=[DataRequired(), Length(max=80)])
    region = SelectField(
        "Region",
        choices=[
            ("Northern Tamil Nadu", "Northern Tamil Nadu"),
            ("Western Tamil Nadu", "Western Tamil Nadu"),
            ("Central Tamil Nadu", "Central Tamil Nadu"),
            ("Southern Tamil Nadu", "Southern Tamil Nadu"),
        ],
        validators=[DataRequired()],
    )
    tagline = StringField("Tagline", validators=[Optional(), Length(max=180)])
    description = TextAreaField("Description", validators=[Optional(), Length(max=1000)])
    cover_photo = FileField(
        "Replace Cover Image (optional)",
        validators=[FileAllowed(["jpg", "jpeg", "png", "webp"], "Images only.")],
    )
    submit = SubmitField("Save District")


class AreaAdminForm(FlaskForm):
    district_id = SelectField("District", coerce=int, validators=[DataRequired()])
    name = StringField("Area / Locality Name", validators=[DataRequired(), Length(min=2, max=120)])
    pincode = StringField("Pincode", validators=[Optional(), Length(max=10)])
    submit = SubmitField("Add Area")


class FacilityAdminForm(FlaskForm):
    name = StringField("Facility Name", validators=[DataRequired(), Length(min=2, max=80)])
    icon_class = StringField("Bootstrap Icon Class", validators=[DataRequired(), Length(max=60)], default="bi-check-circle")
    category = SelectField(
        "Category",
        choices=[
            ("Connectivity", "Connectivity"),
            ("Room", "Room"),
            ("Comfort", "Comfort"),
            ("Dining", "Dining"),
            ("Utility", "Utility"),
            ("Parking", "Parking"),
            ("Security", "Security"),
            ("Service", "Service"),
            ("Community", "Community"),
        ],
        validators=[DataRequired()],
    )
    submit = SubmitField("Add Facility")
