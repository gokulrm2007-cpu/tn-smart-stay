# -*- coding: utf-8 -*-
"""
Builds a complete, interactive STATIC PREVIEW export of TN Smart Stay inside
netlify_site/ so Netlify can host a fast, attractive live preview straight
from GitHub (while the full Flask + MySQL + Scikit-learn app deploys on
Render / Railway / PythonAnywhere).
"""

import json
import os
import shutil
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE_DIR)

from app import create_app
from app.models import District, PGAccommodation
from app.services.ml_service import get_house_metrics, get_pg_rent_metrics
from app.services.tn_data import TN_DISTRICTS

OUT = os.path.join(BASE_DIR, "netlify_site")
STATIC_SRC = os.path.join(BASE_DIR, "app", "static")

COMMON_NAV = """
<div class="bg-navy text-white-50 py-1 px-3 small d-none d-md-block">
  <div class="container d-flex justify-content-between align-items-center">
    <span><i class="bi bi-geo-alt-fill text-emerald me-1"></i><strong>TN Smart Stay</strong> &middot; Public Demo Preview (38 Districts &middot; 267 Areas &middot; 557 Sample PGs)</span>
    <span><i class="bi bi-info-circle me-1"></i>Full MySQL auth, uploads &amp; bookings run in Flask backend</span>
  </div>
</div>
<header class="sticky-top tns-navbar">
  <nav class="navbar navbar-expand-xl py-2" aria-label="Main navigation">
    <div class="container-fluid px-3 px-xxl-5">
      <a class="navbar-brand" href="/index.html">
        <span class="brand-mark"><i class="bi bi-houses-fill"></i></span>
        <span>TN <span class="text-teal">Smart Stay</span></span>
      </a>
      <button class="navbar-toggler border-0" type="button" data-bs-toggle="collapse" data-bs-target="#mainNav"><span class="navbar-toggler-icon"></span></button>
      <div class="collapse navbar-collapse" id="mainNav">
        <ul class="navbar-nav mx-auto align-items-xl-center gap-xl-1 mb-2 mb-xl-0">
          <li class="nav-item"><a class="nav-link" href="/index.html">Home</a></li>
          <li class="nav-item"><a class="nav-link" href="/districts.html">38 Districts</a></li>
          <li class="nav-item dropdown">
            <a class="nav-link dropdown-toggle" href="#" role="button" data-bs-toggle="dropdown">Find PG</a>
            <ul class="dropdown-menu shadow-sm border-0 rounded-3">
              <li><a class="dropdown-item py-2" href="/pgs.html">All PG Listings</a></li>
              <li><hr class="dropdown-divider"></li>
              <li><a class="dropdown-item py-2" href="/pgs.html?category=Men%27s">Men's PG</a></li>
              <li><a class="dropdown-item py-2" href="/pgs.html?category=Women%27s">Women's PG</a></li>
              <li><a class="dropdown-item py-2" href="/pgs.html?category=Co-Living">Co-Living PG</a></li>
            </ul>
          </li>
          <li class="nav-item dropdown">
            <a class="nav-link dropdown-toggle" href="#" role="button" data-bs-toggle="dropdown">ML Predictions</a>
            <ul class="dropdown-menu shadow-sm border-0 rounded-3">
              <li><a class="dropdown-item py-2" href="/house-prediction.html">House Price Prediction</a></li>
              <li><a class="dropdown-item py-2" href="/pg-rent-prediction.html">PG Rent Prediction</a></li>
            </ul>
          </li>
          <li class="nav-item"><a class="nav-link" href="/about.html">About</a></li>
        </ul>
        <div class="d-flex align-items-center gap-2 flex-nowrap flex-shrink-0">
          <a href="/login.html" class="btn btn-sm btn-tns-outline rounded-pill px-3 text-nowrap"><i class="bi bi-person me-1"></i>User Login</a>
          <a href="/admin-login.html" class="btn btn-sm btn-tns-navy rounded-pill px-3 text-nowrap"><i class="bi bi-shield-lock me-1"></i>Admin Login</a>
        </div>
      </div>
    </div>
  </nav>
</header>
"""

COMMON_FOOTER = """
<footer class="tns-footer">
  <div class="container">
    <div class="row g-4 pb-4 border-bottom border-secondary border-opacity-25">
      <div class="col-lg-5">
        <div class="d-flex align-items-center gap-2 mb-2"><span class="brand-mark"><i class="bi bi-houses-fill"></i></span><h5 class="mb-0 text-white">TN Smart Stay</h5></div>
        <p class="small opacity-75">Find Your Stay. Explore 38 Districts. Predict Smart Property Prices. Static showcase exported from the full Flask + MySQL 8+ + Scikit-learn repository.</p>
      </div>
      <div class="col-6 col-lg-3">
        <h6 class="mb-2">Explore</h6>
        <ul class="list-unstyled d-grid gap-1 small">
          <li><a href="/districts.html">All 38 Districts</a></li>
          <li><a href="/pgs.html">Find PG (557 Sample)</a></li>
          <li><a href="/login.html">User Login</a></li>
          <li><a href="/admin-login.html">Admin Login (Password Protected)</a></li>
          <li><a href="/house-prediction.html">House Price Prediction</a></li>
          <li><a href="/pg-rent-prediction.html">PG Rent Prediction</a></li>
          <li><a href="https://github.com/gokulrm2007-cpu/tn-smart-stay" target="_blank" rel="noopener">GitHub Source Code &rarr;</a></li>
        </ul>
      </div>
      <div class="col-6 col-lg-4">
        <h6 class="mb-2">Preview &amp; Analytics Notice</h6>
        <p class="small text-warning mb-2">Netlify serves static HTML/CSS/JS/data only. Full MySQL authentication, owner photo uploads, transactional room allotment, and server-side Joblib ML predictions run in the Python Flask app (see <code>render.yaml</code> / <code>README.md</code>).</p>
        <p class="small mb-0"><span class="badge rounded-pill bg-success bg-opacity-25 text-white border border-success border-opacity-50"><i class="bi bi-fire me-1"></i>Firebase Analytics Connected</span> <span class="opacity-75 ms-1"><code>tn-smart-stay</code> &middot; MySQL 8+ primary DB</span></p>
      </div>
    </div>
    <div class="d-flex flex-wrap justify-content-between pt-3 small opacity-75">
      <span>&copy; 2026 TN Smart Stay – Tamil Nadu PG &amp; Property Platform</span>
      <span>Demo Listings &middot; Synthetic ML Estimates</span>
    </div>
  </div>
</footer>
"""


FIREBASE_ANALYTICS_SNIPPET = """
<!-- Firebase Web Analytics (Analytics only; MySQL 8+ remains the primary database) -->
<script type="module">
  import { initializeApp } from "https://www.gstatic.com/firebasejs/13.5.1/firebase-app.js";
  import { getAnalytics, isSupported } from "https://www.gstatic.com/firebasejs/13.5.1/firebase-analytics.js";

  const firebaseConfig = {
    apiKey: "AIzaSyBUznfVRAa-OqZG7oPzSOqoaoUoNNP3jeE",
    authDomain: "tn-smart-stay.firebaseapp.com",
    projectId: "tn-smart-stay",
    storageBucket: "tn-smart-stay.firebasestorage.app",
    messagingSenderId: "512718629159",
    appId: "1:512718629159:web:0c9f64eb832c8c6a5de102",
    measurementId: "G-W5JK61KENW"
  };

  const app = initializeApp(firebaseConfig);
  isSupported().then((ok) => { if (ok) getAnalytics(app); }).catch(() => {});
</script>
"""


def _page_shell(title: str, body_html: str, extra_head: str = "", extra_scripts: str = "") -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" rel="stylesheet">
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
  <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css" rel="stylesheet">
  {extra_head}
  <link href="/static/css/style.css" rel="stylesheet">
</head>
<body class="d-flex flex-column min-vh-100">
{COMMON_NAV}
<main class="flex-grow-1">
{body_html}
</main>
{COMMON_FOOTER}
<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
{FIREBASE_ANALYTICS_SNIPPET}
{extra_scripts}
</body>
</html>
"""


def build():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    shutil.copytree(STATIC_SRC, os.path.join(OUT, "static"))

    app = create_app("development")
    with app.app_context():
        districts = District.query.order_by(District.name.asc()).all()
        pgs = PGAccommodation.query.order_by(PGAccommodation.is_featured.desc(), PGAccommodation.id.asc()).all()
        tier_map = {d["name"]: d["tier"] for d in TN_DISTRICTS}

        d_counts = {}
        d_beds = {}
        pg_data = []
        for pg in pgs:
            avail = pg.total_available_beds
            d_counts[pg.district_id] = d_counts.get(pg.district_id, 0) + 1
            d_beds[pg.district_id] = d_beds.get(pg.district_id, 0) + avail
            pg_data.append({
                "id": pg.id,
                "name": pg.name,
                "slug": pg.slug,
                "district": pg.district.name,
                "district_slug": pg.district.slug,
                "area": pg.area.name,
                "category": pg.category,
                "min_rent": pg.min_rent,
                "max_rent": pg.max_rent,
                "deposit": pg.security_deposit,
                "available_beds": avail,
                "food": pg.food_available,
                "ac": pg.ac_available,
                "furnished": pg.furnished_status,
                "verified": pg.is_verified,
                "featured": pg.is_featured,
                "policy": pg.policy_notes or "",
                "address": pg.full_address,
                "description": pg.description or "",
                "rules": pg.rules or "",
                "security": pg.security_details or "",
                "lat": pg.latitude,
                "lng": pg.longitude,
                "rating": pg.average_rating,
                "updated": pg.last_availability_update.strftime("%d %b %Y"),
                "image": pg.primary_image_url,
                "images": [{"url": im.image_url, "caption": im.caption or im.image_type} for im in pg.images],
                "facilities": [f.name for f in pg.facilities],
                "rooms": [
                    {
                        "type": r.room_type,
                        "sharing": r.sharing_count,
                        "rent": r.monthly_rent,
                        "ac": r.is_ac,
                        "bath": r.attached_bathroom,
                        "total": r.total_beds,
                        "avail": r.available_beds,
                    }
                    for r in pg.rooms
                ],
                "reviews": [
                    {"name": rv.reviewer_name, "rating": rv.rating, "comment": rv.comment}
                    for rv in pg.reviews
                ],
            })

        dist_data = [
            {
                "name": d.name,
                "slug": d.slug,
                "region": d.region,
                "tagline": d.tagline,
                "description": d.description,
                "cover": d.cover_image,
                "tier": tier_map.get(d.name, 0.8),
                "pg_count": d_counts.get(d.id, 0),
                "available_beds": d_beds.get(d.id, 0),
                "areas": [a.name for a in d.areas],
            }
            for d in districts
        ]

        house_metrics = get_house_metrics()
        rent_metrics = get_pg_rent_metrics()

    with open(os.path.join(OUT, "data", "districts.json"), "w", encoding="utf-8") as f:
        json.dump(dist_data, f)
    with open(os.path.join(OUT, "data", "pgs.json"), "w", encoding="utf-8") as f:
        json.dump(pg_data, f)

    # Shared tiny JS renderer
    shared_js = r"""
    function fmtInr(n){ return '₹' + Math.round(Number(n||0)).toLocaleString('en-IN'); }
    function esc(s){ return String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }
    function pgCard(p){
      const cc = p.category==="Men's" ? 'badge-cat-mens' : (p.category==="Women's" ? 'badge-cat-womens' : 'badge-cat-coliving');
      const vb = p.verified ? '<span class="badge rounded-pill badge-verified"><i class="bi bi-patch-check-fill me-1"></i>Verified</span>' : '<span class="badge rounded-pill badge-demo">Pending</span>';
      return `<div class="col-md-6 col-xl-4"><article class="pg-card h-100 d-flex flex-column">
        <div class="pg-card-media"><img src="${esc(p.image)}" alt="${esc(p.name)}" loading="lazy" onerror="this.src='/static/images/pg-fallback.svg'">
          <div class="pg-badge-stack"><span class="badge rounded-pill ${cc}">${esc(p.category)}</span><div>${vb} <span class="badge rounded-pill badge-demo">Sample</span></div></div>
        </div>
        <div class="p-3 d-flex flex-column flex-grow-1">
          <div class="d-flex justify-content-between gap-2 mb-1">
            <h3 class="h6 mb-0 lh-sm"><a href="/pg.html?slug=${encodeURIComponent(p.slug)}" class="card-link text-navy">${esc(p.name)}</a></h3>
            ${p.rating ? `<span class="badge bg-light text-dark border small"><i class="bi bi-star-fill text-warning me-1"></i>${p.rating}</span>`:''}
          </div>
          <p class="small text-muted mb-2"><i class="bi bi-geo-alt-fill text-teal me-1"></i>${esc(p.area)}, ${esc(p.district)}</p>
          <div class="d-flex flex-wrap gap-1 mb-3">
            ${p.food ? '<span class="amenity-chip"><i class="bi bi-cup-hot text-teal"></i> Food</span>':''}
            <span class="amenity-chip">${p.ac ? '<i class="bi bi-snow text-teal"></i> AC':'Non-AC'}</span>
            <span class="amenity-chip"><i class="bi bi-wifi text-teal"></i> Wi-Fi</span>
          </div>
          <div class="mt-auto pt-2 border-top d-flex justify-content-between align-items-center">
            <div><div class="fw-bold text-navy">${fmtInr(p.min_rent)}<span class="small text-muted fw-normal">/mo</span></div>
            <span class="small fw-semibold ${p.available_beds>0?'text-success':'text-danger'}">${p.available_beds>0?p.available_beds+' beds left':'Full'}</span></div>
            <a href="/pg.html?slug=${encodeURIComponent(p.slug)}" class="btn btn-sm btn-tns-outline">View Details</a>
          </div>
        </div></article></div>`;
    }
    """

    # 1. index.html
    home_body = """
    <section class="hero-section">
      <img src="/static/images/hero-tn-stay.jpg" alt="TN Smart Stay" class="hero-bg-img">
      <div class="hero-overlay"></div>
      <div class="container hero-content">
        <div class="col-lg-10 col-xl-9">
          <span class="hero-badge mb-3"><i class="bi bi-patch-check-fill text-emerald"></i>Tamil Nadu's Smart PG &amp; Property Platform</span>
          <h1 class="mb-3">Find Your Perfect PG Across Tamil Nadu</h1>
          <p class="lead opacity-90 mb-4" style="max-width:680px;">Explore 557 sample PG listings across all 38 districts and 267 localities, inspect rooms &amp; photos, and try our house price and PG rent estimators.</p>
          <form action="/pgs.html" method="GET" class="hero-search-card mb-4">
            <div class="row g-2 align-items-end">
              <div class="col-md-4"><label class="form-label mb-1">District</label><select name="district" id="home-dist" class="form-select"><option value="">All 38 Districts</option></select></div>
              <div class="col-md-3"><label class="form-label mb-1">Category</label><select name="category" class="form-select"><option value="">All Types</option><option value="Men's">Men's PG</option><option value="Women's">Women's PG</option><option value="Co-Living">Co-Living PG</option></select></div>
              <div class="col-md-3"><label class="form-label mb-1">Room Type</label><select name="room" class="form-select"><option value="">Any Room</option><option>Single</option><option>Double</option><option>Triple</option><option>Four Sharing</option></select></div>
              <div class="col-md-2 d-grid"><button type="submit" class="btn btn-tns-primary py-2"><i class="bi bi-search me-1"></i>Search</button></div>
            </div>
          </form>
          <div class="d-flex flex-wrap gap-2">
            <div class="hero-stat-pill"><div class="fs-5 fw-bold">38</div><div class="small opacity-85">TN Districts</div></div>
            <div class="hero-stat-pill"><div class="fs-5 fw-bold">557</div><div class="small opacity-85">Sample PGs</div></div>
            <div class="hero-stat-pill"><div class="fs-5 fw-bold">2 Models</div><div class="small opacity-85">Price &amp; Rent ML</div></div>
            <a href="/districts.html" class="btn btn-outline-light rounded-pill align-self-center ms-md-2 px-4">Explore 38 Districts &rarr;</a>
          </div>
        </div>
      </div>
    </section>

    <section class="py-5"><div class="container">
      <div class="d-flex justify-content-between align-items-end mb-4">
        <div><span class="section-eyebrow">Statewide Coverage</span><h2 class="section-heading">Explore All 38 Districts</h2></div>
        <a href="/districts.html" class="btn btn-tns-outline btn-sm">View All 38</a>
      </div>
      <div class="row g-3" id="home-dist-grid"></div>
      <div class="glass-card p-3 mt-4"><div class="d-flex flex-wrap gap-2" id="home-dist-pills"></div></div>
    </div></section>

    <section class="py-5 bg-white border-top border-bottom"><div class="container">
      <h2 class="section-heading mb-4 text-center">Browse by Category</h2>
      <div class="row g-4">
        <div class="col-md-4"><a href="/pgs.html?category=Men%27s" class="text-decoration-none"><div class="category-showcase shadow-sm"><img src="/static/images/pg/ext-mens.jpg" alt="Men's PG"><div class="category-showcase-overlay"></div><div class="category-showcase-body"><span class="badge rounded-pill badge-cat-mens mb-2">Men's Stay</span><h3 class="h4 text-white mb-0">Men's PG &rarr;</h3></div></div></a></div>
        <div class="col-md-4"><a href="/pgs.html?category=Women%27s" class="text-decoration-none"><div class="category-showcase shadow-sm"><img src="/static/images/pg/ext-womens.jpg" alt="Women's PG"><div class="category-showcase-overlay"></div><div class="category-showcase-body"><span class="badge rounded-pill badge-cat-womens mb-2">Safe &amp; Secure</span><h3 class="h4 text-white mb-0">Women's PG &rarr;</h3></div></div></a></div>
        <div class="col-md-4"><a href="/pgs.html?category=Co-Living" class="text-decoration-none"><div class="category-showcase shadow-sm"><img src="/static/images/pg/ext-coliving.jpg" alt="Co-Living PG"><div class="category-showcase-overlay"></div><div class="category-showcase-body"><span class="badge rounded-pill badge-cat-coliving mb-2">Policy Transparent</span><h3 class="h4 text-white mb-0">Co-Living PG &rarr;</h3></div></div></a></div>
      </div>
    </div></section>

    <section class="py-5"><div class="container">
      <div class="d-flex justify-content-between align-items-end mb-4">
        <div><span class="section-eyebrow">Featured Stays</span><h2 class="section-heading">Popular PG Accommodations</h2></div>
        <a href="/pgs.html" class="btn btn-tns-outline btn-sm">Browse All 557</a>
      </div>
      <div class="row g-4" id="home-featured"></div>
    </div></section>

    <section class="py-5 bg-navy-teal text-white"><div class="container">
      <div class="text-center mb-4"><h2 class="text-white">Smart Property &amp; PG Rent Prediction</h2><p class="opacity-75">Try both interactive estimators trained separately on synthetic Tamil Nadu datasets.</p></div>
      <div class="row g-4">
        <div class="col-md-6"><div class="bg-white text-dark rounded-4 p-4 h-100"><h3 class="h5">House Price Prediction</h3><p class="text-muted small">Estimate residential sale prices across 38 districts with Linear Regression (R²=0.924), Decision Tree, and Random Forest metrics.</p><a href="/house-prediction.html" class="btn btn-tns-navy">Open Estimator &rarr;</a></div></div>
        <div class="col-md-6"><div class="bg-white text-dark rounded-4 p-4 h-100"><h3 class="h5">PG Monthly Rent Prediction</h3><p class="text-muted small">Predict monthly PG bed rent independently with sharing count, AC, food, amenities, and commute distance (R²=0.950).</p><a href="/pg-rent-prediction.html" class="btn btn-tns-primary">Open Estimator &rarr;</a></div></div>
      </div>
    </div></section>
    """
    home_script = f"""<script>{shared_js}
    Promise.all([fetch('/data/districts.json').then(r=>r.json()), fetch('/data/pgs.json').then(r=>r.json())]).then(([dists, pgs]) => {{
      const sel = document.getElementById('home-dist');
      dists.forEach(d => sel.add(new Option(d.name, d.slug)));
      document.getElementById('home-dist-grid').innerHTML = dists.slice(0,8).map(d => `
        <div class="col-6 col-md-4 col-lg-3"><article class="district-card h-100 d-flex flex-column">
          <div class="district-card-media"><img src="${{esc(d.cover)}}" alt="${{esc(d.name)}}" loading="lazy"></div>
          <div class="p-3"><h3 class="h6 mb-1"><a href="/district.html?slug=${{encodeURIComponent(d.slug)}}" class="card-link text-navy">${{esc(d.name)}}</a></h3>
          <p class="small text-muted mb-0">${{d.pg_count}} PGs &middot; <span class="text-success fw-semibold">${{d.available_beds}} beds</span></p></div>
        </article></div>`).join('');
      document.getElementById('home-dist-pills').innerHTML = dists.map(d => `<a href="/district.html?slug=${{encodeURIComponent(d.slug)}}" class="badge rounded-pill text-bg-light border text-navy fw-medium px-3 py-2">${{esc(d.name)}} <span class="text-teal">${{d.pg_count}}</span></a>`).join('');
      document.getElementById('home-featured').innerHTML = pgs.filter(p=>p.featured).slice(0,6).map(pgCard).join('');
    }});
    </script>"""
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write(_page_shell("TN Smart Stay – Tamil Nadu PG & Property Platform", home_body, extra_scripts=home_script))

    # 2. districts.html
    d_body = """
    <section class="page-hero"><div class="container"><h1 class="display-6 fw-bold">Explore All 38 Tamil Nadu Districts</h1><p class="lead opacity-85 mb-0">Filter by region or search any district to view its live sample PG listings.</p></div></section>
    <section class="py-4"><div class="container">
      <div class="glass-card p-3 mb-4"><div class="row g-2">
        <div class="col-md-6"><input id="d-q" type="search" class="form-control" placeholder="Search district name..."></div>
        <div class="col-md-6"><select id="d-reg" class="form-select"><option value="">All Regions (38 Districts)</option><option>Northern Tamil Nadu</option><option>Western Tamil Nadu</option><option>Central Tamil Nadu</option><option>Southern Tamil Nadu</option></select></div>
      </div></div>
      <div class="row g-4" id="d-grid"></div>
    </div></section>
    """
    d_script = f"""<script>{shared_js}
    fetch('/data/districts.json').then(r=>r.json()).then(dists => {{
      const draw = () => {{
        const q = document.getElementById('d-q').value.toLowerCase();
        const reg = document.getElementById('d-reg').value;
        const rows = dists.filter(d => (!q || d.name.toLowerCase().includes(q)) && (!reg || d.region===reg));
        document.getElementById('d-grid').innerHTML = rows.map(d => `<div class="col-sm-6 col-lg-4 col-xl-3"><article class="district-card h-100 d-flex flex-column">
          <div class="district-card-media"><img src="${{esc(d.cover)}}" alt="${{esc(d.name)}}" loading="lazy"></div>
          <div class="p-3 d-flex flex-column flex-grow-1"><h3 class="h6 mb-1"><a href="/district.html?slug=${{encodeURIComponent(d.slug)}}" class="card-link text-navy">${{esc(d.name)}}</a></h3>
          <p class="small text-muted flex-grow-1">${{esc(d.tagline)}}</p>
          <div class="pt-2 border-top small d-flex justify-content-between"><span><strong>${{d.pg_count}}</strong> PGs &middot; <strong class="text-success">${{d.available_beds}}</strong> beds</span><span class="text-teal fw-semibold">Explore &rarr;</span></div></div>
        </article></div>`).join('');
      }};
      document.getElementById('d-q').addEventListener('input', draw);
      document.getElementById('d-reg').addEventListener('change', draw);
      draw();
    }});
    </script>"""
    with open(os.path.join(OUT, "districts.html"), "w", encoding="utf-8") as f:
        f.write(_page_shell("All 38 Districts – TN Smart Stay", d_body, extra_scripts=d_script))

    # 3. district.html (dynamic query-param page)
    dd_body = """
    <section class="district-banner" id="dd-banner"><img id="dd-img" src="/static/images/hero-tn-stay.jpg" alt=""><div class="district-banner-overlay"></div>
      <div class="container district-banner-content"><span class="badge rounded-pill bg-success mb-2" id="dd-region"></span>
        <h1 class="display-5 fw-bold text-white" id="dd-title">District PGs</h1><p class="mb-0 opacity-90" id="dd-desc"></p>
      </div>
    </section>
    <section class="py-4"><div class="container">
      <div class="glass-card p-3 mb-3">
        <div class="small fw-semibold text-navy mb-2"><i class="bi bi-pin-map-fill text-teal me-1"></i>Browse Area-by-Area</div>
        <div class="d-flex flex-wrap gap-2" id="dd-areas"></div>
      </div>
      <div class="d-flex flex-wrap justify-content-between align-items-center mb-3 gap-2">
        <h2 class="h5 mb-0" id="dd-count">Loading listings...</h2>
        <select id="dd-cat" class="form-select form-select-sm" style="width:auto;"><option value="">All Categories</option><option value="Men's">Men's PG</option><option value="Women's">Women's PG</option><option value="Co-Living">Co-Living PG</option></select>
      </div>
      <div class="row g-4" id="dd-grid"></div>
    </div></section>
    """
    dd_script = f"""<script>{shared_js}
    const slug = new URLSearchParams(location.search).get('slug') || 'chennai';
    Promise.all([fetch('/data/districts.json').then(r=>r.json()), fetch('/data/pgs.json').then(r=>r.json())]).then(([dists, pgs]) => {{
      const d = dists.find(x=>x.slug===slug) || dists[0];
      document.title = d.name + ' PG Accommodations – TN Smart Stay';
      document.getElementById('dd-img').src = d.cover;
      document.getElementById('dd-region').textContent = d.region;
      document.getElementById('dd-title').textContent = 'PG Accommodations in ' + d.name;
      document.getElementById('dd-desc').textContent = d.description;
      const list = pgs.filter(p => p.district_slug === d.slug);
      let selArea = '';
      const areaWrap = document.getElementById('dd-areas');
      const drawAreas = () => {{
        const areaCounts = {{}};
        list.forEach(p => {{ areaCounts[p.area] = (areaCounts[p.area]||0) + 1; }});
        areaWrap.innerHTML = `<button type="button" data-area="" class="badge rounded-pill px-3 py-2 border ${{selArea===''?'bg-teal text-white border-teal':'text-bg-light text-navy'}}">All Areas (${{list.length}})</button>` +
          d.areas.map(a => `<button type="button" data-area="${{esc(a)}}" class="badge rounded-pill px-3 py-2 border ${{selArea===a?'bg-teal text-white border-teal':'text-bg-light text-navy'}}">${{esc(a)}} (${{areaCounts[a]||0}})</button>`).join('');
        areaWrap.querySelectorAll('button').forEach(btn => btn.addEventListener('click', ()=>{{ selArea = btn.dataset.area; drawAreas(); draw(); }}));
      }};
      const draw = () => {{
        const c = document.getElementById('dd-cat').value;
        const rows = list.filter(p => (!c || p.category === c) && (!selArea || p.area === selArea));
        document.getElementById('dd-count').textContent = rows.length + ' PG listings in ' + (selArea ? selArea + ', ' : '') + d.name;
        document.getElementById('dd-grid').innerHTML = rows.map(pgCard).join('');
      }};
      document.getElementById('dd-cat').addEventListener('change', draw);
      drawAreas();
      draw();
    }});
    </script>"""
    with open(os.path.join(OUT, "district.html"), "w", encoding="utf-8") as f:
        f.write(_page_shell("District PG Listings – TN Smart Stay", dd_body, extra_scripts=dd_script))

    # 4. pgs.html (full client-side filter over all 456 PGs)
    p_body = """
    <section class="page-hero"><div class="container"><h1 class="display-6 fw-bold">Find PG Accommodations</h1><p class="lead opacity-85 mb-0">Filter all 557 sample PG listings across 38 Tamil Nadu districts and 267 localities instantaneously.</p></div></section>
    <section class="py-4"><div class="container-fluid px-3 px-xl-5"><div class="row g-4">
      <div class="col-lg-3"><div class="glass-card p-3 sticky-lg-top" style="top:86px;">
        <h2 class="h6 mb-3 pb-2 border-bottom">Smart Filters</h2>
        <div class="mb-2"><label class="form-label">Search</label><input id="pf-q" class="form-control form-control-sm" placeholder="Name or locality"></div>
        <div class="mb-2"><label class="form-label">District</label><select id="pf-d" class="form-select form-select-sm"><option value="">All 38 Districts</option></select></div>
        <div class="mb-2"><label class="form-label">Category</label><select id="pf-c" class="form-select form-select-sm"><option value="">All</option><option value="Men's">Men's</option><option value="Women's">Women's</option><option value="Co-Living">Co-Living</option></select></div>
        <div class="mb-2"><label class="form-label">Room Type</label><select id="pf-r" class="form-select form-select-sm"><option value="">Any</option><option>Single</option><option>Double</option><option>Triple</option><option>Four Sharing</option></select></div>
        <div class="mb-2"><label class="form-label">Max Rent (₹)</label><input id="pf-max" type="number" class="form-control form-control-sm" placeholder="25000"></div>
        <div class="mb-2"><label class="form-label">Sort</label><select id="pf-sort" class="form-select form-select-sm"><option value="feat">Featured</option><option value="asc">Rent: Low to High</option><option value="desc">Rent: High to Low</option></select></div>
        <div class="d-grid gap-1 small my-3">
          <label><input id="pf-food" type="checkbox" class="form-check-input me-1"> Food Available</label>
          <label><input id="pf-ac" type="checkbox" class="form-check-input me-1"> AC Rooms</label>
          <label><input id="pf-ver" type="checkbox" class="form-check-input me-1"> Verified Only</label>
        </div>
        <button type="button" id="pf-reset" class="btn btn-sm btn-outline-secondary w-100">Reset Filters</button>
      </div></div>
      <div class="col-lg-9"><h2 class="h5 mb-3" id="pf-count">Loading...</h2><div class="row g-4" id="pf-grid"></div>
      <div class="text-center mt-4"><button id="pf-more" class="btn btn-tns-outline d-none">Load More Listings</button></div></div>
    </div></div></section>
    """
    p_script = f"""<script>{shared_js}
    const qp = new URLSearchParams(location.search);
    let shown = 12, filtered = [];
    Promise.all([fetch('/data/districts.json').then(r=>r.json()), fetch('/data/pgs.json').then(r=>r.json())]).then(([dists, pgs]) => {{
      const dSel = document.getElementById('pf-d');
      dists.forEach(d => dSel.add(new Option(d.name, d.slug)));
      if(qp.get('district')) dSel.value = qp.get('district');
      if(qp.get('category')) document.getElementById('pf-c').value = qp.get('category');
      if(qp.get('room')) document.getElementById('pf-r').value = qp.get('room');
      const run = (reset=true) => {{
        if(reset) shown = 12;
        const q = document.getElementById('pf-q').value.toLowerCase();
        const d = dSel.value, c = document.getElementById('pf-c').value, rt = document.getElementById('pf-r').value;
        const max = Number(document.getElementById('pf-max').value || 0);
        const food = document.getElementById('pf-food').checked, ac = document.getElementById('pf-ac').checked, ver = document.getElementById('pf-ver').checked;
        filtered = pgs.filter(p =>
          (!q || (p.name+' '+p.area+' '+p.district).toLowerCase().includes(q)) &&
          (!d || p.district_slug===d) && (!c || p.category===c) &&
          (!rt || p.rooms.some(x=>x.type===rt)) &&
          (!max || p.min_rent <= max) &&
          (!food || p.food) && (!ac || p.ac) && (!ver || p.verified)
        );
        const s = document.getElementById('pf-sort').value;
        if(s==='asc') filtered.sort((a,b)=>a.min_rent-b.min_rent);
        if(s==='desc') filtered.sort((a,b)=>b.min_rent-a.min_rent);
        document.getElementById('pf-count').textContent = filtered.length + ' PG listing(s) found';
        document.getElementById('pf-grid').innerHTML = filtered.slice(0, shown).map(pgCard).join('') || '<div class="col-12"><div class="glass-card p-5 text-center"><h4>No PGs found</h4></div></div>';
        document.getElementById('pf-more').classList.toggle('d-none', filtered.length <= shown);
      }};
      ['pf-q','pf-d','pf-c','pf-r','pf-max','pf-sort','pf-food','pf-ac','pf-ver'].forEach(id => document.getElementById(id).addEventListener('input', ()=>run(true)));
      document.getElementById('pf-more').addEventListener('click', ()=>{{ shown += 12; run(false); }});
      document.getElementById('pf-reset').addEventListener('click', ()=>{{
        document.getElementById('pf-q').value=''; dSel.value=''; document.getElementById('pf-c').value=''; document.getElementById('pf-r').value='';
        document.getElementById('pf-max').value=''; ['pf-food','pf-ac','pf-ver'].forEach(id=>document.getElementById(id).checked=false); run(true);
      }});
      run(true);
    }});
    </script>"""
    with open(os.path.join(OUT, "pgs.html"), "w", encoding="utf-8") as f:
        f.write(_page_shell("Find PG Accommodations – TN Smart Stay", p_body, extra_scripts=p_script))

    # 5. pg.html (detail gallery + Leaflet map)
    pg_head = '<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" crossorigin="">'
    pg_body = """<section class="py-4"><div class="container" id="pg-detail-root"><div class="glass-card p-5 text-center">Loading PG details...</div></div></section>"""
    pg_script = f"""<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" crossorigin=""></script><script>{shared_js}
    const slug = new URLSearchParams(location.search).get('slug');
    fetch('/data/pgs.json').then(r=>r.json()).then(pgs => {{
      const p = pgs.find(x=>x.slug===slug) || pgs[0];
      document.title = p.name + ' – TN Smart Stay';
      document.getElementById('pg-detail-root').innerHTML = `
        <nav class="small mb-3"><a href="/index.html">Home</a> &rsaquo; <a href="/district.html?slug=${{encodeURIComponent(p.district_slug)}}">${{esc(p.district)}}</a> &rsaquo; <span>${{esc(p.name)}}</span></nav>
        <div class="d-flex flex-wrap justify-content-between align-items-end mb-3 gap-2">
          <div><span class="badge rounded-pill badge-demo mb-2">Sample Demo Listing &middot; ${{esc(p.category)}} PG</span><h1 class="h2 mb-1">${{esc(p.name)}}</h1><p class="text-muted mb-0"><i class="bi bi-geo-alt-fill text-teal me-1"></i>${{esc(p.address)}}</p></div>
          <div class="text-end"><div class="fs-2 fw-bold text-navy">${{fmtInr(p.min_rent)}}<span class="fs-6 fw-normal text-muted">/mo</span></div><div class="small text-success fw-semibold">${{p.available_beds}} beds listed available</div></div>
        </div>
        <div class="alert alert-info small mb-4"><strong>Availability Notice:</strong> Room availability is based on the latest update (${{p.updated}}). Please confirm before visiting.</div>
        <div class="row g-4">
          <div class="col-lg-8">
            <div class="glass-card p-3 mb-4"><div class="gallery-main mb-2"><img id="g-main" src="${{esc(p.image)}}" alt="${{esc(p.name)}}"></div>
              <div class="row g-2">${{p.images.map((im,i)=>`<div class="col-3 col-sm-2"><button type="button" class="gallery-thumb w-100 ${{i===0?'active':''}}" onclick="document.getElementById('g-main').src='${{esc(im.url)}}'"><img src="${{esc(im.url)}}" alt="${{esc(im.caption)}}"></button></div>`).join('')}}</div>
            </div>
            <div class="glass-card p-4 mb-4"><h2 class="h5">Room Types &amp; Availability</h2><div class="table-wrapper"><table class="table table-sm small align-middle"><thead><tr><th>Room</th><th>AC</th><th>Monthly Rent</th><th>Available</th></tr></thead><tbody>${{p.rooms.map(r=>`<tr><td class="fw-semibold">${{esc(r.type)}}</td><td>${{r.ac?'AC':'Non-AC'}}</td><td class="fw-bold">${{fmtInr(r.rent)}}/mo</td><td><span class="badge ${{r.avail>0?'bg-success-subtle text-success':'bg-danger-subtle text-danger'}}">${{r.avail}} / ${{r.total}}</span></td></tr>`).join('')}}</tbody></table></div></div>
            <div class="glass-card p-4 mb-4"><h2 class="h5">Facilities</h2><div class="d-flex flex-wrap gap-2">${{p.facilities.map(f=>`<span class="amenity-chip">${{esc(f)}}</span>`).join('')}}</div></div>
            <div class="glass-card p-4 mb-4"><h2 class="h5">Location Map</h2><div id="pg-map"></div></div>
          </div>
          <div class="col-lg-4"><div class="glass-card p-4 sticky-lg-top" style="top:86px;">
            <h2 class="h5 mb-2">Request Room Allotment</h2>
            <p class="small text-muted">Transactional room allotment, login, owner verification, and image uploads run in the full Flask + MySQL backend.</p>
            <div class="bg-soft-teal rounded-3 p-3 small mb-3"><strong>Policy:</strong> ${{esc(p.policy || p.category + ' PG accommodation')}}</div>
            <a href="/pgs.html" class="btn btn-tns-outline w-100">Browse More PGs</a>
          </div></div>
        </div>`;
      if(typeof L !== 'undefined' && p.lat && p.lng){{
        const map = L.map('pg-map').setView([p.lat, p.lng], 13);
        L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png',{{attribution:'&copy; OpenStreetMap'}}).addTo(map);
        L.marker([p.lat, p.lng]).addTo(map).bindPopup('<strong>'+esc(p.name)+'</strong>').openPopup();
      }}
    }});
    </script>"""
    with open(os.path.join(OUT, "pg.html"), "w", encoding="utf-8") as f:
        f.write(_page_shell("PG Details – TN Smart Stay", pg_body, extra_head=pg_head, extra_scripts=pg_script))

    # 6. house-prediction.html
    hp_body = f"""
    <section class="page-hero"><div class="container"><h1 class="display-6 fw-bold">Tamil Nadu House Price Prediction</h1><p class="lead opacity-85 mb-0">Interactive preview estimator aligned with our trained Scikit-learn model metrics (synthetic dataset).</p></div></section>
    <section class="py-4"><div class="container">
      <div class="alert alert-warning small"><strong>Preview Mode:</strong> Static Netlify preview runs the calibrated coefficient formula in-browser; the full Flask backend executes the saved <code>.joblib</code> Scikit-learn pipelines directly.</div>
      <div class="row g-4">
        <div class="col-lg-6"><div class="glass-card p-4"><h2 class="h5 mb-3">Property Inputs</h2>
          <form id="hp-form" class="row g-3">
            <div class="col-md-6"><label class="form-label">District</label><select id="hp-d" class="form-select"></select></div>
            <div class="col-md-6"><label class="form-label">Property Type</label><select id="hp-t" class="form-select"><option value="1">Apartment</option><option value="1.12">Independent House</option><option value="1.38">Villa</option><option value="1.08">Row House</option></select></div>
            <div class="col-md-4"><label class="form-label">Area (sq.ft)</label><input id="hp-a" type="number" value="1250" min="300" class="form-control"></div>
            <div class="col-md-4"><label class="form-label">Bedrooms</label><input id="hp-b" type="number" value="3" min="1" max="8" class="form-control"></div>
            <div class="col-md-4"><label class="form-label">Age (yrs)</label><input id="hp-age" type="number" value="4" min="0" max="60" class="form-control"></div>
            <div class="col-md-6"><label class="form-label">Parking</label><select id="hp-p" class="form-select"><option value="220000">Covered</option><option value="90000">Open</option><option value="0">None</option></select></div>
            <div class="col-md-6"><label class="form-label">Furnishing</label><select id="hp-f" class="form-select"><option value="450000">Furnished</option><option value="200000" selected>Semi-Furnished</option><option value="0">Unfurnished</option></select></div>
            <div class="col-12 d-grid"><button type="submit" class="btn btn-tns-primary py-2">Estimate House Price</button></div>
          </form>
        </div></div>
        <div class="col-lg-6">
          <div class="prediction-result-box mb-4"><div class="small opacity-75">Estimated Property Sale Price</div><div class="prediction-price-value my-2" id="hp-out">₹ —</div><div class="small opacity-85" id="hp-sub">Select inputs and click Estimate</div></div>
          <div class="glass-card p-3"><h3 class="h6 mb-2">Scikit-learn Trained Metrics</h3><table class="table table-sm small mb-0"><thead><tr><th>Model</th><th>MAE</th><th>RMSE</th><th>R²</th></tr></thead><tbody>
            {"".join(f'<tr><td>{m["label"]}</td><td>₹{m["mae"]:,.0f}</td><td>₹{m["rmse"]:,.0f}</td><td class="fw-bold">{m["r2"]:.4f}</td></tr>' for m in house_metrics.get("models", {}).values())}
          </tbody></table></div>
        </div>
      </div>
      <div class="row g-4 mt-2">
        <div class="col-md-7"><div class="glass-card p-3"><img src="/static/images/ml/house_model_comparison.png" class="img-fluid rounded" alt="House model comparison"></div></div>
        <div class="col-md-5"><div class="glass-card p-3"><img src="/static/images/ml/house_actual_vs_pred.png" class="img-fluid rounded" alt="Actual vs predicted"></div></div>
      </div>
    </div></section>
    """
    hp_script = f"""<script>{shared_js}
    let tiers = {{}};
    fetch('/data/districts.json').then(r=>r.json()).then(ds => {{
      const sel = document.getElementById('hp-d');
      ds.forEach(d => {{ sel.add(new Option(d.name, d.tier)); tiers[d.name]=d.tier; }});
      sel.selectedIndex = ds.findIndex(x=>x.name==='Chennai');
      const calc = () => {{
        const tier = Number(sel.value||1), area = Number(document.getElementById('hp-a').value||1200);
        const bhks = Number(document.getElementById('hp-b').value||3), age = Number(document.getElementById('hp-age').value||4);
        const mult = Number(document.getElementById('hp-t').value||1), park = Number(document.getElementById('hp-p').value||0), furn = Number(document.getElementById('hp-f').value||0);
        const price = Math.max(850000, area * 3100 * tier * mult * Math.max(0.68, 1 - age*0.011) + bhks*300000 + park + furn);
        document.getElementById('hp-out').textContent = fmtInr(price);
        document.getElementById('hp-sub').textContent = 'Approx. ' + fmtInr(price/Math.max(1,area)) + ' / sq.ft. (Synthetic estimate)';
      }};
      document.getElementById('hp-form').addEventListener('submit', e => {{ e.preventDefault(); calc(); }});
      calc();
    }});
    </script>"""
    with open(os.path.join(OUT, "house-prediction.html"), "w", encoding="utf-8") as f:
        f.write(_page_shell("House Price Prediction – TN Smart Stay", hp_body, extra_scripts=hp_script))

    # 7. pg-rent-prediction.html
    rp_body = f"""
    <section class="page-hero"><div class="container"><h1 class="display-6 fw-bold">PG Monthly Rent Prediction</h1><p class="lead opacity-85 mb-0">Separate monthly PG rent estimator aligned with our trained Scikit-learn PG rent pipeline.</p></div></section>
    <section class="py-4"><div class="container">
      <div class="alert alert-warning small"><strong>Preview Mode:</strong> Static Netlify preview computes the calibrated estimate in-browser; the full Flask backend calls the persisted <code>.joblib</code> models directly.</div>
      <div class="row g-4">
        <div class="col-lg-6"><div class="glass-card p-4"><h2 class="h5 mb-3">Room &amp; Amenity Inputs</h2>
          <form id="rp-form" class="row g-3">
            <div class="col-md-6"><label class="form-label">District</label><select id="rp-d" class="form-select"></select></div>
            <div class="col-md-6"><label class="form-label">PG Category</label><select id="rp-c" class="form-select"><option value="0.96">Men's PG</option><option value="1.02">Women's PG</option><option value="1.18">Co-Living PG</option></select></div>
            <div class="col-md-6"><label class="form-label">Room Type</label><select id="rp-r" class="form-select"><option value="1.55">Single (1)</option><option value="1.05" selected>Double (2)</option><option value="0.78">Triple (3)</option><option value="0.63">Four Sharing (4)</option></select></div>
            <div class="col-md-6"><label class="form-label">Distance (km)</label><input id="rp-km" type="number" step="0.5" value="2.0" class="form-control"></div>
            <div class="col-12 small d-flex flex-wrap gap-3">
              <label><input id="rp-ac" type="checkbox" checked class="form-check-input me-1">AC</label>
              <label><input id="rp-food" type="checkbox" checked class="form-check-input me-1">Food</label>
              <label><input id="rp-bath" type="checkbox" checked class="form-check-input me-1">Attached Bath</label>
              <label><input id="rp-wifi" type="checkbox" checked class="form-check-input me-1">Wi-Fi</label>
              <label><input id="rp-laundry" type="checkbox" class="form-check-input me-1">Laundry</label>
            </div>
            <div class="col-12 d-grid"><button type="submit" class="btn btn-tns-primary py-2">Estimate Monthly Rent</button></div>
          </form>
        </div></div>
        <div class="col-lg-6">
          <div class="prediction-result-box mb-4"><div class="small opacity-75">Estimated Monthly PG Rent</div><div class="prediction-price-value my-2" id="rp-out">₹ —</div><div class="small opacity-85">Per bed estimate (Synthetic demo dataset)</div></div>
          <div class="glass-card p-3"><h3 class="h6 mb-2">Scikit-learn Trained Metrics</h3><table class="table table-sm small mb-0"><thead><tr><th>Model</th><th>MAE</th><th>RMSE</th><th>R²</th></tr></thead><tbody>
            {"".join(f'<tr><td>{m["label"]}</td><td>₹{m["mae"]:,.0f}</td><td>₹{m["rmse"]:,.0f}</td><td class="fw-bold">{m["r2"]:.4f}</td></tr>' for m in rent_metrics.get("models", {}).values())}
          </tbody></table></div>
        </div>
      </div>
      <div class="row g-4 mt-2">
        <div class="col-md-7"><div class="glass-card p-3"><img src="/static/images/ml/pg_rent_model_comparison.png" class="img-fluid rounded" alt="PG rent model comparison"></div></div>
        <div class="col-md-5"><div class="glass-card p-3"><img src="/static/images/ml/pg_rent_actual_vs_pred.png" class="img-fluid rounded" alt="Actual vs predicted"></div></div>
      </div>
    </div></section>
    """
    rp_script = f"""<script>{shared_js}
    fetch('/data/districts.json').then(r=>r.json()).then(ds => {{
      const sel = document.getElementById('rp-d');
      ds.forEach(d => sel.add(new Option(d.name, d.tier)));
      sel.selectedIndex = ds.findIndex(x=>x.name==='Chennai');
      const calc = () => {{
        const tier = Number(sel.value||1), cm = Number(document.getElementById('rp-c').value||1), rm = Number(document.getElementById('rp-r').value||1);
        const km = Number(document.getElementById('rp-km').value||2);
        const base = 7200 * (0.55 + 0.62 * tier) * cm * rm * Math.max(0.84, 1 - Math.max(0, km-1.5)*0.015);
        const add = (document.getElementById('rp-ac').checked?1400:0) + (document.getElementById('rp-food').checked?2400:0) +
                    (document.getElementById('rp-bath').checked?650:0) + (document.getElementById('rp-wifi').checked?350:0) +
                    (document.getElementById('rp-laundry').checked?450:0) + 700;
        document.getElementById('rp-out').textContent = fmtInr(Math.round((base+add)/10)*10) + '/mo';
      }};
      document.getElementById('rp-form').addEventListener('submit', e => {{ e.preventDefault(); calc(); }});
      calc();
    }});
    </script>"""
    with open(os.path.join(OUT, "pg-rent-prediction.html"), "w", encoding="utf-8") as f:
        f.write(_page_shell("PG Rent Prediction – TN Smart Stay", rp_body, extra_scripts=rp_script))

    # 8. login.html (Dedicated User / Resident & PG Owner Login — separate from Admin)
    login_body = """
    <section class="py-5">
      <div class="container">
        <div class="row justify-content-center align-items-stretch g-0 shadow-lg rounded-4 overflow-hidden bg-white" style="max-width: 960px; margin-inline: auto;">
          <div class="col-md-5 d-none d-md-flex flex-column justify-content-between p-4 text-white bg-navy-teal">
            <div>
              <span class="badge rounded-pill bg-success bg-opacity-25 text-white border border-light border-opacity-25 mb-3">Resident &amp; PG Owner Portal</span>
              <h2 class="text-white h3 mb-2">User Login</h2>
              <p class="small opacity-85">Browse 557 sample PG accommodations across all 38 districts and 267 localities of Tamil Nadu, compare facilities, and estimate house or PG rent prices.</p>
            </div>
            <div class="bg-white bg-opacity-10 rounded-3 p-3 small">
              <div class="fw-semibold mb-1"><i class="bi bi-info-circle me-1"></i>Demo Mode Notice</div>
              <div>Real accounts, password hashing (Werkzeug), and MySQL persistence run in the Flask backend. This static Netlify page previews the User login flow without requiring any real credentials.</div>
            </div>
          </div>

          <div class="col-md-7 p-4 p-lg-5">
            <div class="d-flex align-items-center gap-2 mb-1">
              <i class="bi bi-person-circle text-teal fs-4"></i>
              <h1 class="h3 mb-0">User / Owner Sign In</h1>
            </div>
            <p class="text-muted small mb-4">For students, working professionals, and PG owners. Administrators must use the separate Admin Login page.</p>

            <form id="user-login-form">
              <div class="mb-3">
                <label class="form-label" for="ul-role">Account Type</label>
                <select id="ul-role" class="form-select">
                  <option value="user" selected>Resident / Student</option>
                  <option value="owner">PG Owner</option>
                </select>
              </div>
              <div class="mb-3">
                <label class="form-label" for="ul-name">Full Name</label>
                <input id="ul-name" type="text" class="form-control" placeholder="e.g., Priya M.">
              </div>
              <div class="mb-3">
                <label class="form-label" for="ul-email">Email Address</label>
                <input id="ul-email" type="email" class="form-control" placeholder="you@example.com" required>
              </div>
              <div class="mb-4">
                <label class="form-label" for="ul-pwd">Password</label>
                <div class="input-group">
                  <input id="ul-pwd" type="password" class="form-control" placeholder="Enter your password (UI preview)" required>
                  <button class="btn btn-outline-secondary" type="button" id="ul-toggle-pwd" aria-label="Show password"><i class="bi bi-eye"></i></button>
                </div>
              </div>
              <div class="d-grid gap-2">
                <button type="submit" class="btn btn-tns-primary py-2"><i class="bi bi-box-arrow-in-right me-1"></i>Sign In as User</button>
              </div>
            </form>

            <div id="ul-status" class="alert alert-success small mt-3 d-none"></div>

            <div class="border-top pt-3 mt-4 small text-center">
              <i class="bi bi-shield-lock text-navy me-1"></i>Are you an Administrator?
              <a href="/admin-login.html" class="fw-semibold text-navy">Go to Admin Login &rarr;</a>
            </div>
          </div>
        </div>
      </div>
    </section>
    """
    login_script = """<script>
    document.getElementById('ul-toggle-pwd').addEventListener('click', () => {
      const i = document.getElementById('ul-pwd');
      const show = i.type === 'password';
      i.type = show ? 'text' : 'password';
      document.querySelector('#ul-toggle-pwd i').className = show ? 'bi bi-eye-slash' : 'bi bi-eye';
    });
    document.getElementById('user-login-form').addEventListener('submit', (e) => {
      e.preventDefault();
      const role = document.getElementById('ul-role').value;
      const email = document.getElementById('ul-email').value.trim();
      const name = document.getElementById('ul-name').value.trim() || email.split('@')[0] || 'Demo User';
      sessionStorage.setItem('tns_user_role', role);
      sessionStorage.setItem('tns_user_name', name);
      const st = document.getElementById('ul-status');
      st.classList.remove('d-none');
      st.textContent = 'Signed in (Demo) as ' + name + ' (' + role + '). Redirecting to PG directory...';
      setTimeout(() => { location.href = '/pgs.html'; }, 400);
    });
    </script>"""
    with open(os.path.join(OUT, "login.html"), "w", encoding="utf-8") as f:
        f.write(_page_shell("User Login – TN Smart Stay", login_body, extra_scripts=login_script))

    # 8b. admin-login.html (Dedicated Password-Protected Admin Login — SHA-256 demo gate)
    admin_login_body = """
    <section class="py-5">
      <div class="container">
        <div class="row justify-content-center align-items-stretch g-0 shadow-lg rounded-4 overflow-hidden bg-white" style="max-width: 920px; margin-inline: auto;">
          <div class="col-md-5 d-none d-md-flex flex-column justify-content-between p-4 text-white bg-navy">
            <div>
              <span class="badge rounded-pill bg-warning text-dark mb-3"><i class="bi bi-shield-lock-fill me-1"></i>Restricted Portal</span>
              <h2 class="text-white h3 mb-2">Admin Login</h2>
              <p class="small opacity-75">Enter the Administrator password to unlock the TN Smart Stay Admin Dashboard (all 38 districts, 267 localities, 557 sample PGs &amp; analytics).</p>
            </div>
            <div class="bg-white bg-opacity-10 rounded-3 p-3 small">
              <div class="fw-semibold mb-1"><i class="bi bi-key-fill text-warning me-1"></i>Security Note</div>
              <div>This static Netlify gate verifies a SHA-256 hash in the browser for demo preview only. Full server-side Admin authentication (Werkzeug + MySQL + RBAC) runs at <code>/admin/login</code> in the Flask backend.</div>
            </div>
          </div>

          <div class="col-md-7 p-4 p-lg-5">
            <div class="d-flex align-items-center gap-2 mb-1">
              <i class="bi bi-shield-check text-teal fs-4"></i>
              <h1 class="h3 mb-0">Administrator Sign In</h1>
            </div>
            <p class="text-muted small mb-4">Protected access — enter your Administrator ID and password.</p>

            <form id="admin-login-form">
              <div class="mb-3">
                <label class="form-label" for="al-email">Admin Email / ID</label>
                <input id="al-email" type="text" class="form-control" autocomplete="username" placeholder="admin@tnsmartstay.example" required>
              </div>
              <div class="mb-4">
                <label class="form-label" for="al-pwd">Admin Password <span class="text-danger">*</span></label>
                <div class="input-group">
                  <input id="al-pwd" type="password" class="form-control" autocomplete="current-password" placeholder="Enter admin password" required>
                  <button class="btn btn-outline-secondary" type="button" id="al-toggle-pwd" aria-label="Show password"><i class="bi bi-eye"></i></button>
                </div>
              </div>
              <div id="al-error" class="alert alert-danger small py-2 d-none" role="alert"></div>
              <div id="al-ok" class="alert alert-success small py-2 d-none" role="status"></div>
              <div class="d-grid gap-2">
                <button type="submit" class="btn btn-tns-navy py-2"><i class="bi bi-shield-lock me-1"></i>Verify Password &amp; Enter Admin</button>
              </div>
            </form>

            <div class="border-top pt-3 mt-4 small text-center">
              Resident or PG Owner? <a href="/login.html" class="fw-semibold text-teal">Go to User Login &rarr;</a>
            </div>
          </div>
        </div>
      </div>
    </section>
    """
    admin_login_script = """<script>
    const ADMIN_PASS_SHA256 = "3808ee20fb2792ae7af3265839dee13cfe04f25635fdf45f5bbf530f3b81b105";
    async function sha256Hex(str) {
      const buf = new TextEncoder().encode(str);
      const hash = await crypto.subtle.digest("SHA-256", buf);
      return Array.from(new Uint8Array(hash)).map(b => b.toString(16).padStart(2, "0")).join("");
    }
    document.getElementById('al-toggle-pwd').addEventListener('click', () => {
      const i = document.getElementById('al-pwd');
      const show = i.type === 'password';
      i.type = show ? 'text' : 'password';
      document.querySelector('#al-toggle-pwd i').className = show ? 'bi bi-eye-slash' : 'bi bi-eye';
    });
    document.getElementById('admin-login-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const errEl = document.getElementById('al-error');
      const okEl = document.getElementById('al-ok');
      errEl.classList.add('d-none');
      okEl.classList.add('d-none');

      const email = document.getElementById('al-email').value.trim();
      const pwd = document.getElementById('al-pwd').value;
      if (!pwd) {
        errEl.textContent = "Please enter the administrator password.";
        errEl.classList.remove('d-none');
        return;
      }
      const digest = await sha256Hex(pwd);
      if (digest !== ADMIN_PASS_SHA256) {
        errEl.textContent = "Incorrect administrator password. Access denied.";
        errEl.classList.remove('d-none');
        document.getElementById('al-pwd').focus();
        return;
      }
      sessionStorage.setItem('tns_admin_unlocked', '1');
      sessionStorage.setItem('tns_demo_role', 'admin');
      sessionStorage.setItem('tns_demo_name', email || 'Administrator');
      okEl.textContent = "Password verified. Opening Admin Dashboard...";
      okEl.classList.remove('d-none');
      setTimeout(() => { location.href = '/admin.html'; }, 350);
    });
    </script>"""
    with open(os.path.join(OUT, "admin-login.html"), "w", encoding="utf-8") as f:
        f.write(_page_shell("Admin Login – TN Smart Stay", admin_login_body, extra_scripts=admin_login_script))

    # 9. admin.html (Interactive Admin Dashboard Preview using live exported JSON + Chart.js)
    admin_body = f"""
    <section class="page-hero">
      <div class="container">
        <div class="d-flex flex-wrap justify-content-between align-items-center gap-3">
          <div>
            <span class="badge rounded-pill bg-warning text-dark mb-2"><i class="bi bi-shield-lock-fill me-1"></i>Admin Dashboard &middot; Public Demo Preview</span>
            <h1 class="h2 fw-bold mb-1">TN Smart Stay Admin Dashboard</h1>
            <p class="small opacity-85 mb-0">Signed in preview as: <strong id="adm-who">Demo Administrator</strong> &middot; Live analytics across all 38 districts, 267 localities &amp; 557 sample PGs.</p>
          </div>
          <div class="d-flex gap-2">
            <a href="/admin-login.html" class="btn btn-outline-light btn-sm rounded-pill px-3" id="adm-logout"><i class="bi bi-box-arrow-right me-1"></i>Lock / Sign Out</a>
          </div>
        </div>
      </div>
    </section>

    <section class="py-4">
      <div class="container-fluid px-3 px-xl-5">
        <div class="alert alert-warning border-0 shadow-sm small mb-4">
          <i class="bi bi-info-circle-fill me-1"></i>
          <strong>Static Demo Mode:</strong> Verification and allotment actions update interactively inside your browser preview and reset on refresh. Real role-based authentication, CSRF protection, and MySQL persistence run in the Flask backend (<a href="https://github.com/gokulrm2007-cpu/tn-smart-stay" target="_blank" rel="noopener">GitHub Repo</a>).
        </div>

        <!-- KPI Row -->
        <div class="row g-3 mb-4" id="adm-kpis"></div>

        <!-- Charts Row -->
        <div class="row g-4 mb-4">
          <div class="col-lg-8">
            <div class="glass-card p-4 h-100">
              <h2 class="h6 mb-3"><i class="bi bi-bar-chart text-teal me-1"></i>District-Wise PG Count (All 38 Official Districts)</h2>
              <div style="height: 270px;"><canvas id="admDistChart"></canvas></div>
            </div>
          </div>
          <div class="col-lg-4">
            <div class="glass-card p-4 h-100">
              <h2 class="h6 mb-3"><i class="bi bi-pie-chart text-teal me-1"></i>PG Category Split</h2>
              <div style="height: 225px;"><canvas id="admCatChart"></canvas></div>
              <div class="d-flex justify-content-around small text-center mt-2" id="adm-cat-nums"></div>
            </div>
          </div>
        </div>

        <!-- Tabs -->
        <ul class="nav nav-pills flex-wrap gap-2 mb-3" role="tablist">
          <li class="nav-item"><button class="nav-link active rounded-pill" data-bs-toggle="pill" data-bs-target="#tab-verify" type="button">PG Verification</button></li>
          <li class="nav-item"><button class="nav-link rounded-pill" data-bs-toggle="pill" data-bs-target="#tab-districts" type="button">38 Districts &amp; 267 Areas</button></li>
          <li class="nav-item"><button class="nav-link rounded-pill" data-bs-toggle="pill" data-bs-target="#tab-allot" type="button">Allotment Requests (Demo)</button></li>
          <li class="nav-item"><button class="nav-link rounded-pill" data-bs-toggle="pill" data-bs-target="#tab-ml" type="button">ML Models Summary</button></li>
        </ul>

        <div class="tab-content">
          <div class="tab-pane fade show active" id="tab-verify">
            <div class="glass-card p-4">
              <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
                <h2 class="h5 mb-0">Verify / Manage Sample PG Listings</h2>
                <div class="d-flex gap-2">
                  <input id="adm-pg-q" type="search" class="form-control form-control-sm" placeholder="Filter by PG or district..." style="width: 220px;">
                  <select id="adm-pg-status" class="form-select form-select-sm" style="width: 150px;">
                    <option value="">All Statuses</option>
                    <option value="Verified">Verified</option>
                    <option value="Pending Verification">Pending Review</option>
                    <option value="Rejected">Rejected</option>
                  </select>
                </div>
              </div>
              <div class="table-wrapper" style="max-height: 440px;">
                <table class="table table-hover align-middle small">
                  <thead><tr><th>PG Name</th><th>District / Area</th><th>Category</th><th>Min Rent</th><th>Beds</th><th>Status</th><th>Demo Action</th></tr></thead>
                  <tbody id="adm-pg-rows"></tbody>
                </table>
              </div>
            </div>
          </div>

          <div class="tab-pane fade" id="tab-districts">
            <div class="glass-card p-4">
              <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
                <h2 class="h5 mb-0">All 38 Districts &amp; Expanded Localities</h2>
                <input id="adm-d-q" type="search" class="form-control form-control-sm" placeholder="Search district or locality..." style="width: 240px;">
              </div>
              <div class="table-wrapper" style="max-height: 440px;">
                <table class="table table-hover align-middle small">
                  <thead><tr><th>#</th><th>District</th><th>Region</th><th>Localities</th><th>PGs</th><th>Open Beds</th><th>View</th></tr></thead>
                  <tbody id="adm-d-rows"></tbody>
                </table>
              </div>
            </div>
          </div>

          <div class="tab-pane fade" id="tab-allot">
            <div class="glass-card p-4">
              <h2 class="h5 mb-3">Sample Room Allotment Queue (Demo)</h2>
              <div class="table-wrapper">
                <table class="table table-hover align-middle small">
                  <thead><tr><th>Code</th><th>Applicant (Demo)</th><th>PG &amp; Room</th><th>Move-in</th><th>Status</th><th>Action</th></tr></thead>
                  <tbody id="adm-allot-rows"></tbody>
                </table>
              </div>
            </div>
          </div>

          <div class="tab-pane fade" id="tab-ml">
            <div class="row g-4">
              <div class="col-md-6"><div class="glass-card p-4">
                <h2 class="h6 mb-3"><i class="bi bi-house-check text-teal me-1"></i>House Price Prediction Models</h2>
                <table class="table table-sm small mb-3"><thead><tr><th>Algorithm</th><th>MAE</th><th>RMSE</th><th>R²</th></tr></thead><tbody>
                  {"".join(f'<tr><td>{m["label"]}</td><td>₹{m["mae"]:,.0f}</td><td>₹{m["rmse"]:,.0f}</td><td class="fw-bold">{m["r2"]:.4f}</td></tr>' for m in house_metrics.get("models", {}).values())}
                </tbody></table>
                <a href="/house-prediction.html" class="btn btn-sm btn-tns-navy">Open Estimator &rarr;</a>
              </div></div>
              <div class="col-md-6"><div class="glass-card p-4">
                <h2 class="h6 mb-3"><i class="bi bi-calculator text-emerald me-1"></i>PG Rent Prediction Models</h2>
                <table class="table table-sm small mb-3"><thead><tr><th>Algorithm</th><th>MAE</th><th>RMSE</th><th>R²</th></tr></thead><tbody>
                  {"".join(f'<tr><td>{m["label"]}</td><td>₹{m["mae"]:,.0f}</td><td>₹{m["rmse"]:,.0f}</td><td class="fw-bold">{m["r2"]:.4f}</td></tr>' for m in rent_metrics.get("models", {}).values())}
                </tbody></table>
                <a href="/pg-rent-prediction.html" class="btn btn-sm btn-tns-primary">Open Estimator &rarr;</a>
              </div></div>
            </div>
          </div>
        </div>
      </div>
    </section>
    """
    admin_script = f"""<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.4/dist/chart.umd.min.js"></script><script>{shared_js}
    if (sessionStorage.getItem('tns_admin_unlocked') !== '1') {{
      document.querySelector('main').innerHTML = `
        <section class="py-5"><div class="container"><div class="glass-card p-5 text-center mx-auto" style="max-width:520px;">
          <i class="bi bi-shield-lock-fill display-3 text-navy"></i>
          <h1 class="h4 mt-3">Administrator Password Required</h1>
          <p class="text-muted small mb-4">This Admin Dashboard is separated from User Login. Please sign in with the Administrator password to continue.</p>
          <div class="d-flex justify-content-center gap-2">
            <a href="/admin-login.html" class="btn btn-tns-navy px-4"><i class="bi bi-key me-1"></i>Go to Admin Login</a>
            <a href="/login.html" class="btn btn-tns-outline">User Login</a>
          </div>
        </div></div></section>`;
      throw new Error('Admin login required');
    }}
    const demoName = sessionStorage.getItem('tns_demo_name');
    if (demoName) document.getElementById('adm-who').textContent = demoName;
    document.getElementById('adm-logout').addEventListener('click', () => {{
      sessionStorage.removeItem('tns_admin_unlocked');
      sessionStorage.removeItem('tns_demo_role');
      sessionStorage.removeItem('tns_demo_name');
    }});

    Promise.all([fetch('/data/districts.json').then(r=>r.json()), fetch('/data/pgs.json').then(r=>r.json())]).then(([dists, pgs]) => {{
      pgs.forEach(p => {{ p.statusLabel = p.verified ? 'Verified' : 'Pending Verification'; }});
      const totalAreas = dists.reduce((s,d) => s + (d.areas ? d.areas.length : 0), 0);
      const totalBeds = pgs.reduce((s,p) => s + (p.available_beds || 0), 0);

      const renderKpis = () => {{
        const ver = pgs.filter(p => p.statusLabel === 'Verified').length;
        const pend = pgs.filter(p => p.statusLabel === 'Pending Verification').length;
        const kpis = [
          ['Districts', dists.length, 'bi-map', 'bg-primary-subtle text-primary'],
          ['Localities / Areas', totalAreas, 'bi-pin-map', 'bg-info-subtle text-info'],
          ['Total PGs', pgs.length, 'bi-buildings', 'bg-soft-teal text-teal'],
          ['Verified PGs', ver, 'bi-patch-check', 'bg-soft-green text-emerald'],
          ['Pending Review', pend, 'bi-hourglass-split', 'bg-warning-subtle text-warning'],
          ['Open Beds', totalBeds, 'bi-door-open', 'bg-success-subtle text-success']
        ];
        document.getElementById('adm-kpis').innerHTML = kpis.map(([l,v,ic,c]) =>
          `<div class="col-6 col-md-4 col-xl-2"><div class="stat-card h-100"><span class="stat-icon ${{c}}"><i class="bi ${{ic}}"></i></span><div><div class="fs-4 fw-bold text-navy lh-1">${{v}}</div><div class="small text-muted mt-1">${{l}}</div></div></div></div>`
        ).join('');
      }};
      renderKpis();

      // Charts
      const mens = pgs.filter(p=>p.category==="Men's").length;
      const womens = pgs.filter(p=>p.category==="Women's").length;
      const coliv = pgs.filter(p=>p.category==="Co-Living").length;
      new Chart(document.getElementById('admDistChart'), {{
        type: 'bar',
        data: {{ labels: dists.map(d=>d.name), datasets: [{{ label: 'PG Listings', data: dists.map(d=>d.pg_count), backgroundColor: '#0f766e', borderRadius: 4 }}] }},
        options: {{ responsive: true, maintainAspectRatio: false, plugins: {{ legend: {{ display: false }} }}, scales: {{ x: {{ ticks: {{ font: {{ size: 9 }}, maxRotation: 60, minRotation: 45 }} }}, y: {{ beginAtZero: true }} }} }}
      }});
      new Chart(document.getElementById('admCatChart'), {{
        type: 'doughnut',
        data: {{ labels: ["Men's PG", "Women's PG", "Co-Living PG"], datasets: [{{ data: [mens, womens, coliv], backgroundColor: ['#0d2b52', '#0f766e', '#10b981'] }}] }},
        options: {{ responsive: true, maintainAspectRatio: false }}
      }});
      document.getElementById('adm-cat-nums').innerHTML =
        `<div><strong class="text-navy">${{mens}}</strong><div class="text-muted">Men's</div></div>
         <div><strong class="text-teal">${{womens}}</strong><div class="text-muted">Women's</div></div>
         <div><strong class="text-emerald">${{coliv}}</strong><div class="text-muted">Co-Living</div></div>`;

      // Verification table
      const drawPgs = () => {{
        const q = document.getElementById('adm-pg-q').value.toLowerCase();
        const st = document.getElementById('adm-pg-status').value;
        const rows = pgs.filter(p => (!q || (p.name+' '+p.district+' '+p.area).toLowerCase().includes(q)) && (!st || p.statusLabel === st)).slice(0, 40);
        document.getElementById('adm-pg-rows').innerHTML = rows.map(p => {{
          const cls = p.statusLabel==='Verified'?'badge-verified':(p.statusLabel==='Rejected'?'bg-danger text-white':'badge-demo');
          return `<tr>
            <td><a href="/pg.html?slug=${{encodeURIComponent(p.slug)}}" class="fw-semibold text-navy">${{esc(p.name)}}</a></td>
            <td>${{esc(p.area)}}, ${{esc(p.district)}}</td>
            <td>${{esc(p.category)}}</td>
            <td>${{fmtInr(p.min_rent)}}</td>
            <td>${{p.available_beds}}</td>
            <td><span class="badge rounded-pill ${{cls}}">${{esc(p.statusLabel)}}</span></td>
            <td class="text-nowrap">
              <button type="button" class="btn btn-sm btn-success py-0 px-2" data-id="${{p.id}}" data-act="Verified">Verify</button>
              <button type="button" class="btn btn-sm btn-outline-danger py-0 px-2" data-id="${{p.id}}" data-act="Rejected">Reject</button>
            </td></tr>`;
        }}).join('');
        document.querySelectorAll('#adm-pg-rows button').forEach(b => b.addEventListener('click', () => {{
          const pg = pgs.find(x => String(x.id) === b.dataset.id);
          if (pg) {{ pg.statusLabel = b.dataset.act; renderKpis(); drawPgs(); }}
        }}));
      }};
      document.getElementById('adm-pg-q').addEventListener('input', drawPgs);
      document.getElementById('adm-pg-status').addEventListener('change', drawPgs);
      drawPgs();

      // Districts table
      const drawDists = () => {{
        const q = document.getElementById('adm-d-q').value.toLowerCase();
        const rows = dists.filter(d => !q || d.name.toLowerCase().includes(q) || (d.areas||[]).some(a=>a.toLowerCase().includes(q)));
        document.getElementById('adm-d-rows').innerHTML = rows.map((d,i) => `<tr>
          <td>${{i+1}}</td>
          <td class="fw-semibold text-navy">${{esc(d.name)}}</td>
          <td>${{esc(d.region)}}</td>
          <td class="small text-muted" style="max-width:340px;">${{esc((d.areas||[]).join(', '))}}</td>
          <td><strong>${{d.pg_count}}</strong></td>
          <td class="text-success fw-semibold">${{d.available_beds}}</td>
          <td><a href="/district.html?slug=${{encodeURIComponent(d.slug)}}" class="btn btn-sm btn-tns-outline py-0 px-2">Open</a></td></tr>`).join('');
      }};
      document.getElementById('adm-d-q').addEventListener('input', drawDists);
      drawDists();

      // Sample allotment queue
      const sampleReqs = [
        {{ code: 'TNS-DEMO-101', name: 'Karthik S. (Sample)', pg: pgs[0]?.name || 'Demo PG', room: 'Double Sharing', date: '05 Jan 2027', status: 'Pending' }},
        {{ code: 'TNS-DEMO-102', name: 'Priya M. (Sample)', pg: pgs[1]?.name || 'Demo PG', room: 'Single Occupancy', date: '10 Jan 2027', status: 'Pending' }},
        {{ code: 'TNS-DEMO-103', name: 'Arjun R. (Sample)', pg: pgs[2]?.name || 'Demo PG', room: 'Triple Sharing', date: '12 Jan 2027', status: 'Approved' }}
      ];
      const drawReqs = () => {{
        document.getElementById('adm-allot-rows').innerHTML = sampleReqs.map((r,idx) => {{
          const cls = r.status==='Approved'?'bg-success':(r.status==='Pending'?'bg-warning text-dark':'bg-danger');
          return `<tr><td class="fw-semibold">${{r.code}}</td><td>${{esc(r.name)}}</td><td>${{esc(r.pg)}}<div class="text-muted">${{r.room}}</div></td><td>${{r.date}}</td>
            <td><span class="badge rounded-pill ${{cls}}">${{r.status}}</span></td>
            <td>${{r.status==='Pending'?`<button class="btn btn-sm btn-success py-0 px-2 me-1" data-i="${{idx}}" data-s="Approved">Approve</button><button class="btn btn-sm btn-outline-danger py-0 px-2" data-i="${{idx}}" data-s="Rejected">Reject</button>`:'&mdash;'}}</td></tr>`;
        }}).join('');
        document.querySelectorAll('#adm-allot-rows button').forEach(b => b.addEventListener('click', () => {{
          sampleReqs[Number(b.dataset.i)].status = b.dataset.s; drawReqs();
        }}));
      }};
      drawReqs();
    }});
    </script>"""
    with open(os.path.join(OUT, "admin.html"), "w", encoding="utf-8") as f:
        f.write(_page_shell("Admin Dashboard (Demo) – TN Smart Stay", admin_body, extra_scripts=admin_script))

    # 10. about.html & 404.html
    about_body = """<section class="page-hero"><div class="container"><h1 class="display-6 fw-bold">About TN Smart Stay</h1></div></section>
    <section class="py-5"><div class="container"><div class="glass-card p-4">
      <h2 class="h4">Full-Stack Architecture &amp; Deployment Note</h2>
      <p class="text-muted">This Netlify site is a static preview exported directly from the TN Smart Stay Flask + MySQL 8+ + Scikit-learn repository so visitors can explore all 38 districts, 267 localities, 557 sample PG listings, photo galleries, Leaflet maps, and ML evaluation charts.</p>
      <p class="text-muted mb-0">For the complete dynamic backend (user/owner/admin authentication, MySQL relational persistence, image uploads, and transactional bed allotment), deploy the repository to Render or Railway using the included <code>render.yaml</code> and <code>Procfile</code>.</p>
    </div></div></section>"""
    with open(os.path.join(OUT, "about.html"), "w", encoding="utf-8") as f:
        f.write(_page_shell("About – TN Smart Stay", about_body))

    with open(os.path.join(OUT, "404.html"), "w", encoding="utf-8") as f:
        f.write(_page_shell("Page Not Found – TN Smart Stay", '<section class="py-5 text-center"><div class="container"><h1 class="display-2 fw-bold text-navy">404</h1><p>Page not found.</p><a href="/index.html" class="btn btn-tns-primary">Go Home</a></div></section>'))

    with open(os.path.join(OUT, "netlify.toml"), "w", encoding="utf-8") as f:
        f.write('[build]\n  publish = "."\n\n[[redirects]]\n  from = "/*"\n  to = "/404.html"\n  status = 404\n')

    print(f"Netlify static preview built successfully in: {OUT}")
    print(f"Exported {len(dist_data)} districts and {len(pg_data)} PG listings to JSON.")


if __name__ == "__main__":
    build()
