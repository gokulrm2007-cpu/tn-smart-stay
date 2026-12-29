# TN Smart Stay – Tamil Nadu PG & Property Platform

**Tagline:** *Find Your Stay. Explore 38 Districts. Predict Smart Property Prices.*

A complete, responsive, database-driven Flask + MySQL 8+ + Bootstrap 5 + Scikit-learn web application built for B.Sc Computer Science final-year project and professional internship demonstration.

- **GitHub Repository:** https://github.com/gokulrm2007-cpu/tn-smart-stay
- **Public Netlify Demo (No login required):** https://tn-smart-stay.netlify.app
- **Firebase Project (Web Analytics Connected):** `tn-smart-stay` (`G-W5JK61KENW` — Analytics only; **MySQL 8+** remains the primary database). Firebase Hosting config (`firebase.json`, `.firebaserc`) is also ready for `https://tn-smart-stay.web.app`.
- **Detailed Source Code & Viva Explanation:** [PROJECT_EXPLANATION.md](PROJECT_EXPLANATION.md)
- **MySQL 8+ Relational Schema:** [schema.sql](schema.sql)
- **Automated MySQL Setup Script:** [scripts/setup_mysql.py](scripts/setup_mysql.py)
- **Cloud Deployment Guide (Railway MySQL + Render):** [DEPLOY_RAILWAY_RENDER.md](DEPLOY_RAILWAY_RENDER.md)

---

## Key Features

- **All 38 Tamil Nadu Districts:** Dynamic database-driven district directory and individual `/districts/<slug>` pages with unique generated district cover banners, PG counts, average min rent, and open bed counts.
- **456 Sample PG Listings (12 per district):** Explicitly labelled demonstration listings spanning **Men's PG**, **Women's PG**, and **Co-Living PG**, each with 3–4 room types, synced bed availability, facilities, rules, sample reviews, and 6-photo galleries.
- **Multi-Filter Search & Live AJAX Updates:** Filter simultaneously by District, Area, Category, Room Type, Rent Range, Food, AC, Verified status, Available beds, Facilities, Keyword, and Sort order with pagination.
- **Dedicated PG Details Page:** Interactive photo gallery switcher, room availability table, owner's last-updated timestamp & disclaimer, Leaflet.js + OpenStreetMap location map, enquiry form, reviews, and private room allotment request form.
- **Transactional Room Allotment System:** Prevents double bed allocation using database transactions and row-level locking (`SELECT ... FOR UPDATE` on MySQL 8+). Supports `Pending`, `Approved`, `Rejected`, and `Cancelled` statuses with automatic notifications.
- **Role-Based Dashboards:**
  - **Resident User:** Track allotment requests, cancel bookings, post reviews, view prediction history & notifications.
  - **PG Owner:** Create/edit PG listings, upload multiple validated photos, add/update room rent & bed availability, approve/reject incoming allotment requests.
  - **Administrator:** Analytics charts (Chart.js district bar chart & category donut), verify/reject PGs, manage 38 districts & areas, manage facilities, toggle user status, moderate images, review enquiries & ML history.
- **Two Separate Machine Learning Pipelines (Scikit-learn + Joblib):**
  1. **House Price Prediction** (`/house-price-prediction`) – Linear Regression, Decision Tree Regressor, Random Forest Regressor.
  2. **PG Monthly Rent Prediction** (`/pg-rent-prediction`) – Completely separate model trained on PG room/amenity features.
  - Both show MAE, MSE, RMSE, R², Matplotlib/Seaborn comparison charts, and user history.

---

## Technology Stack

- **Backend:** Python 3.10+ (tested on 3.14.6), Flask 3.1, Flask-SQLAlchemy, Flask-Login, Flask-WTF, Flask-Migrate, PyMySQL, Werkzeug
- **Database:** MySQL 8.0+ (primary relational schema in `schema.sql`), SQLAlchemy ORM with 17 relational tables, explicit foreign keys & indexes
- **Frontend:** HTML5, CSS3, Bootstrap 5.3, Bootstrap Icons, ES6+ JavaScript, Leaflet.js (OpenStreetMap), Chart.js
- **ML & Data:** Pandas, NumPy, Scikit-learn, Joblib, Matplotlib, Seaborn, Pillow

---

## Windows 11 Setup Instructions

### 1. Prerequisites
- Python 3.10+ installed and added to `PATH`
- MySQL Server 8.0+ (MySQL Installer / MySQL Workbench / XAMPP MariaDB)

### 2. Clone / Open Project & Create Virtual Environment
```powershell
cd C:\Users\gokul\.gemini\antigravity\scratch\tn_smart_stay
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure Environment Variables
```powershell
Copy-Item .env.example .env
```
Edit `.env` and set your **real MySQL password**, a strong random `SECRET_KEY`, and your preferred demo account passwords. **Never commit `.env` to Git.**

### 4. Set Up MySQL 8+ Database
Start your MySQL service (e.g., via Services or MySQL Workbench), then create the database and schema:
```powershell
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS tn_smart_stay CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
mysql -u root -p tn_smart_stay < schema.sql
```
*(Alternatively, run `schema.sql` directly inside MySQL Workbench.)*

### 5. Optional Flask-Migrate Commands
```powershell
$env:FLASK_APP = "run.py"
flask db init
flask db migrate -m "Initial schema"
flask db upgrade
```

### 6. Generate District Banners & Train Both ML Models
```powershell
python scripts\generate_district_banners.py
python ml\train_house_model.py
python ml\train_pg_rent_model.py
```

### 7. Seed All 38 Districts & 456 Sample PG Listings
```powershell
python seed_data.py
```

### 8. Run the Application
```powershell
python run.py
```
Open your browser at: **http://127.0.0.1:5000**

---

## Local Preview Without MySQL Installed

> **Environment Limitation Notice:** On machines where MySQL Server 8+ is not yet installed, you can explicitly enable the local SQLite testing fallback in `.env` so you can preview and run tests immediately:
> ```env
> USE_SQLITE_FALLBACK=1
> ```
> By default (`USE_SQLITE_FALLBACK=0`), the app connects strictly to **MySQL 8+** (`mysql+pymysql://...`). All tables, foreign keys, indexes, and transactional queries are designed for MySQL 8+.

---

## Default Demo Account Setup

`seed_data.py` reads credentials from `.env` (or falls back to `.env.example` placeholder values strictly for local demo seeding):

| Role | Environment Variable Keys | Access |
|------|---------------------------|--------|
| **Admin** | `ADMIN_EMAIL` / `ADMIN_PASSWORD` | Full Admin Dashboard (`/admin/dashboard`) |
| **PG Owner** | `DEMO_OWNER_EMAIL` / `DEMO_OWNER_PASSWORD` | Owner Dashboard (`/owner/dashboard`) |
| **Resident** | `DEMO_USER_EMAIL` / `DEMO_USER_PASSWORD` | Profile, Allotment Requests, Reviews |

> **Security Tip:** Always change the default passwords in `.env` before presenting or deploying the app.

---

## Running Automated Tests
```powershell
pytest -v
```

---

## Transparency & Limitations

1. **Sample Data:** All 456 pre-seeded PG listings, operator details, and sample reviews are fictional demonstration records clearly badged `Sample` in the UI.
2. **Synthetic ML Datasets:** Both House Price and PG Rent models are trained on clearly labelled synthetic Tamil Nadu datasets (`ml/house_price/tn_house_prices_synthetic.csv` and `ml/pg_rent/tn_pg_rent_synthetic.csv`). Predictions are indicative estimates only — not guaranteed market valuations.
3. **Private Allotment Workflow:** Bed allotment requests represent a private PG enquiry/booking workflow, not a government accommodation system.
4. **Local Photography:** Built-in photorealistic PG images and generated 38-district cover banners are stored locally under `app/static/images/` to prevent broken external links.

---

## Troubleshooting

- **`Can't connect to MySQL server`**: Verify the `MySQL80` Windows service is running (`services.msc`) and confirm `DB_HOST`, `DB_PORT`, `DB_USER`, and `DB_PASSWORD` in `.env`.
- **`Model file not found`**: Run `python ml\train_house_model.py` and `python ml\train_pg_rent_model.py` to generate `.joblib` files in `ml/saved_models/`.
- **`CSRF token missing`**: Ensure cookies are enabled and submit forms through the rendered web pages.
