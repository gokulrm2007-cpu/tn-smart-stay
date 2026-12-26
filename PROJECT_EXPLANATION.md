# TN Smart Stay – Complete Source Code & Architecture Explanation

This document explains every module, database table, machine-learning pipeline, route, and security control in **TN Smart Stay – Tamil Nadu PG & Property Platform** for project review, internship evaluation, and final-year viva presentation.

---

## 1. High-Level Architecture

```text
Browser (Bootstrap 5 + JS + Leaflet + Chart.js)
        │
        ▼
Flask Application Factory (app/__init__.py)
  ├── Blueprints (app/routes/)
  │     ├── main.py        → Homepage, About, Contact, /uploads serving
  │     ├── auth.py        → Register (User/Owner), Login, Logout, Profile, Notifications
  │     ├── districts.py   → /districts (38 cards) & dynamic /districts/<slug>
  │     ├── pg.py          → Find PG, Men's, Women's, Co-Living, PG Details, Booking, Reviews
  │     ├── owner.py       → Owner Dashboard, PG CRUD, Rooms, Availability, Photo Uploads
  │     ├── admin.py       → Admin Dashboard, Analytics, Verification, Users/Areas/Enquiries
  │     ├── predictions.py → Separate House Price & PG Monthly Rent ML Pages
  │     └── api.py         → REST JSON endpoints (live filtering, areas, stats, ML APIs)
  ├── Forms & Validation (app/forms/forms.py)   → Flask-WTF + CSRF + Server-side validation
  ├── Services (app/services/)
  │     ├── tn_data.py     → Authoritative 38 TN districts + 166 areas + 16 facilities
  │     ├── helpers.py     → RBAC decorators, Pillow image verification, transactional booking
  │     └── ml_service.py  → Joblib pipeline loader + cached inference
  └── ORM Models (app/models/models.py)         → 17 SQLAlchemy relational tables
        │
        ▼
MySQL 8.0+ (Primary: schema.sql / Flask-Migrate)
  (Optional local SQLite fallback ONLY via USE_SQLITE_FALLBACK=1)
```

---

## 2. File-by-File Source Code Walkthrough

### Core Entry & Config
- **`run.py`** – Entry point that instantiates `create_app()` and starts the Flask server (used directly on Windows or via `gunicorn` in `Procfile` / `render.yaml`).
- **`config.py`** – Environment-driven configuration supporting `DevelopmentConfig`, `ProductionConfig`, and `TestingConfig`. Builds `mysql+pymysql://...` URIs by default from `.env` (`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`). Also enforces cookie hardening (`HttpOnly`, `SameSite=Lax`), CSRF protection, and `MAX_CONTENT_LENGTH` upload limits.
- **`app/__init__.py`** – Application factory registering Flask-SQLAlchemy, Flask-Login, Flask-Migrate, CSRFProtect, the custom `inr` Jinja filter (`₹` Indian formatting), global district dropdown context, all 8 Blueprints, and custom `403`, `404`, `413`, and `500` error pages.
- **`app/extensions.py`** – Centralizes extension instances to avoid circular imports.

### Database Layer (`schema.sql` & `app/models/models.py`)
Implements **17 normalized relational tables** with primary keys, foreign keys, unique constraints, and B-tree indexes on `district_id`, `area_id`, `category`, `min_rent`, `verification_status`, and `email`:

1. `roles` – `user`, `owner`, `admin`
2. `users` – Werkzeug password hashes, active flag, role FK
3. `districts` – All **38 Tamil Nadu districts** with slugs, regions, coordinates, taglines, cover images
4. `areas` – **166 localities** mapped to districts with unique `(district_id, name)`
5. `pg_owners` – Business profile & owner verification status linked 1:1 with `users`
6. `pg_accommodations` – Core PG entity with category (`Men's`, `Women's`, `Co-Living`), policy notes, min/max rent, food/AC/furnishing flags, verification status, `is_sample` transparency flag, and `last_availability_update`
7. `pg_images` – Gallery entries (`building`, `bedroom`, `bathroom`, `dining`, `facility`) with `is_primary` and `sort_order`
8. `rooms` – Room types (`Single`, `Double`, `Triple`, `Four Sharing`), monthly rent, AC, attached bath, `total_beds`, `occupied_beds`
9. `facilities` – Master amenities table with Bootstrap Icon class names
10. `pg_facilities` – Many-to-many join table between PGs and facilities
11. `availability` – Synced 1:1 bed availability tracker per room with `last_updated_at` and `updated_by_id`
12. `allotment_requests` – Unique `request_code` (`TNS-YYMM-XXXXXX`), status workflow (`Pending`, `Approved`, `Rejected`, `Cancelled`), decision notes, and audit timestamps
13. `house_price_predictions` – Saved history of residential sale-price ML estimates
14. `pg_rent_predictions` – Saved history of monthly PG rent ML estimates
15. `reviews` – Ratings and comments (demo reviews explicitly marked `is_sample=True`)
16. `notifications` – In-app user/owner alerts with read tracking
17. `enquiries` – General contact messages and PG-specific enquiries

### Transactional Double-Booking Prevention (`app/services/helpers.py`)
`process_allotment_decision()` protects bed allocation atomically:
- Uses `SELECT ... FOR UPDATE` row locking on MySQL 8+ (via SQLAlchemy `.with_for_update()`).
- Re-verifies `request.status == "Pending"` and `availability.available_beds > 0`.
- Decrements `available_beds` by 1 and increments `occupied_beds` by 1 inside the same database transaction.
- Updates `last_availability_update`, saves a user notification, and commits atomically (rolling back immediately if full or on any error).
- Cancelling an `Approved` request automatically restores the bed count back to `rooms` and `availability`.

### Secure Image Uploads (`app/services/helpers.py`)
`save_uploaded_image()`:
1. Sanitizes original filename via `werkzeug.utils.secure_filename`.
2. Checks allowlisted extensions (`png`, `jpg`, `jpeg`, `webp`).
3. Opens and verifies actual image bytes using **Pillow** (`img.verify()`) to reject disguised scripts/non-image files.
4. Converts to RGB, resizes huge photos safely (`thumbnail((1600, 1200))`), and stores under a random `UUID4` filename inside `uploads/pg/` or `uploads/districts/`.
5. Saves only the relative path in MySQL.

### Machine Learning Pipelines (`ml/`)
Two **completely separate** Scikit-learn pipelines ensure house sale prices and monthly PG rents are never mixed:
1. **`ml/train_house_model.py`** → Generates 4,180 clearly labelled synthetic Tamil Nadu residential records (`ml/house_price/tn_house_prices_synthetic.csv`) covering all 38 districts, handles missing values with `SimpleImputer`, encodes categoricals with `OneHotEncoder(handle_unknown="ignore")`, scales numeric features with `StandardScaler`, evaluates **Linear Regression**, **Decision Tree Regressor**, and **Random Forest Regressor** (80/20 split, MAE, MSE, RMSE, R²), saves `.joblib` pipelines + metrics JSON to `ml/saved_models/`, and generates Matplotlib/Seaborn charts under `app/static/images/ml/`.
   - Linear Regression: `R² = 0.9244`, `MAE = ₹367,701`, `RMSE = ₹571,270`
   - Random Forest Regressor: `R² = 0.8554`, `MAE = ₹547,276`, `RMSE = ₹790,236`
   - Decision Tree Regressor: `R² = 0.7794`, `MAE = ₹704,273`, `RMSE = ₹975,985`
2. **`ml/train_pg_rent_model.py`** → Separate 4,180-record synthetic Tamil Nadu PG rent dataset (`ml/pg_rent/tn_pg_rent_synthetic.csv`) trained on district, locality, PG category, room type, sharing count, AC, food, attached bath, Wi-Fi, laundry, furnishing, parking, and distance to college/workplace.
   - Linear Regression: `R² = 0.9497`, `MAE = ₹549`, `RMSE = ₹744`
   - Random Forest Regressor: `R² = 0.9097`, `MAE = ₹761`, `RMSE = ₹996`
   - Decision Tree Regressor: `R² = 0.8772`, `MAE = ₹876`, `RMSE = ₹1,162`

### REST API Endpoints (`app/routes/api.py`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/districts/<id>/areas` | Dynamic locality lookup for dependent dropdowns |
| `GET` | `/api/districts/stats` | All 38 districts with PG count and open bed count |
| `GET` | `/api/pgs` | Multi-filter, sortable, paginated JSON PG search |
| `GET` | `/api/pgs/<id>/availability` | Room-level availability and update timestamp |
| `POST` | `/api/predict/house-price` | JSON house sale price inference |
| `POST` | `/api/predict/pg-rent` | JSON monthly PG rent inference |

### Static Netlify Preview & Full-Stack Deployment
- **`scripts/build_netlify_preview.py`** exports all 38 districts, 456 sample PG listings, images, and charts into **`netlify_site/`** (configured via **`netlify.toml`**) for fast static hosting on Netlify.
- **`Procfile`**, **`render.yaml`**, and **`runtime.txt`** configure full-stack Python hosting (Gunicorn + Flask + ML + MySQL) on **Render** or **Railway**.

---

## 3. Security Controls Summary
- **Password Hashing:** `werkzeug.security.generate_password_hash` / `check_password_hash`
- **Role-Based Access Control (RBAC):** `@role_required("owner", "admin")` and `@role_required("admin")` decorators return HTTP `403` for unauthorized roles
- **CSRF Protection:** Global `Flask-WTF` CSRF tokens on all POST forms
- **SQL Injection Prevention:** Parameterized queries via SQLAlchemy ORM only
- **Secrets Management:** Credentials loaded from `.env`; `.env`, `instance/`, and `.netlify/` are strictly excluded via `.gitignore`
- **File Upload Safety:** Extension allowlist + Pillow binary verification + UUID renaming + 8 MB cap

---

## 4. Automated Test Coverage (`tests/test_app.py`)
Run `pytest -v` (all **10 tests passing**):
1. Homepage, static pages & category routes
2. All **38** dynamic district pages
3. Combined multi-filter JSON search API & empty-result case
4. User registration & login (valid + invalid credentials)
5. RBAC protection on `/owner/*` and `/admin/*`
6. Owner PG creation, photo upload, and admin verification flow
7. Transactional double-booking prevention when last bed is taken
8. Both ML prediction web pages and JSON prediction APIs
9. Contact enquiry persistence
10. PG details, profile, owner dashboard, and invalid upload rejection
