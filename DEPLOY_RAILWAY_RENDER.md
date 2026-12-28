# TN Smart Stay — Railway MySQL + Render deployment

This repository contains two experiences:

- `netlify_site/` is the static preview currently published on Netlify.
- `app/` is the full Flask application. It includes database-backed authentication, PG owner/admin dashboards, property management, bookings, and prediction pages.

Deploy the full Flask application to Render first. Railway hosts the MySQL database. Do not put database credentials in frontend JavaScript or commit them to Git.

## 1. Create the Railway MySQL database

1. Sign in to Railway and create a new project.
2. Add a **MySQL** database service.
3. Open the MySQL service's **Variables** tab. Railway supplies values such as `MYSQLHOST`, `MYSQLPORT`, `MYSQLUSER`, `MYSQLPASSWORD`, `MYSQLDATABASE`, and often `MYSQL_URL`.
4. Open the database's **Connect** section and enable/use its TCP Proxy/public connection details for access from Render. Render cannot use Railway's private hostname because the services are on different platforms.
5. Keep the host, port, database name, username and password private.

## 2. Create the schema and sample data

The project includes `schema.sql`, SQLAlchemy models, and `seed_data.py`. The seeder creates the tables and inserts the 38 districts, localities, sample PG listings, room/availability records, and demo roles/accounts.

For the easiest initial setup, run the seeder once from your own computer against the Railway **public TCP proxy** connection:

```powershell
# In the project root, activate your virtual environment first.
Copy-Item .env.example .env
```

Edit `.env` and set:

```env
FLASK_ENV=production
SECRET_KEY=replace-with-a-long-random-secret
DATABASE_URL=mysql+pymysql://DB_USER:URL_ENCODED_PASSWORD@PUBLIC_HOST:PUBLIC_PORT/DB_NAME?charset=utf8mb4
USE_SQLITE_FALLBACK=0
ADMIN_EMAIL=your-admin-email@example.com
ADMIN_PASSWORD=use-a-unique-long-password
DEMO_OWNER_EMAIL=owner-demo@example.com
DEMO_OWNER_PASSWORD=use-a-unique-long-password
DEMO_USER_EMAIL=user-demo@example.com
DEMO_USER_PASSWORD=use-a-unique-long-password
```

Replace every example value. URL-encode special characters in the database username/password (for example `@` becomes `%40`). Do not share the resulting URL in chat or commit `.env`.

Install and seed:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python seed_data.py
```

The seed data is fictional demonstration content. Run `python seed_data.py` only once for the initial database unless you intentionally want to add missing demo records. Do not use the sample accounts for real users.

## 3. Deploy the Flask app to Render

1. Push this updated project to a GitHub repository you control.
2. In Render, choose **New → Blueprint** and select that repository. Render reads `render.yaml`.
3. When the service is created, open **Environment** and add `DATABASE_URL` using the Railway public TCP proxy details:

```text
mysql+pymysql://DB_USER:URL_ENCODED_PASSWORD@PUBLIC_HOST:PUBLIC_PORT/DB_NAME?charset=utf8mb4
```

4. Confirm `USE_SQLITE_FALLBACK=0` and `FLASK_ENV=production`.
5. Keep the generated `SECRET_KEY`; do not replace it with a public value.
6. Deploy. Wait for the build to finish and the health check `/healthz` to return HTTP 200 with `{"status":"ok","database":"connected"}`.

If Render's service already exists, set the same environment variables in its dashboard and trigger a new deploy.

## 4. Verify the live application

Open the Render service URL. Check:

- `/healthz` — Flask and MySQL connectivity
- `/` — homepage
- `/register` and `/login` — account flow
- `/districts` — district directory
- `/pgs` — PG listings
- `/admin/login` — admin login page (use the admin credentials configured before seeding)

The route names above are from the Flask application. If a page redirects to login, sign in with the relevant account.

## 5. Connect the Netlify domain after Render is live

The current Netlify deployment is a static preview backed by JSON files in `netlify_site/data/`; it does not automatically use the Flask database. The complete database-backed app is served by Render.

After Render is deployed and tested, decide whether to:

- use the Render URL as the primary application URL; or
- configure a Netlify proxy/rewrite to the Render URL and test every route and asset path before making it public.

Do not add a guessed backend URL to Netlify. Use the exact Render URL after it exists. A proxy/rewrite must send page routes and static assets to Flask, not only `/api/*`, because this project renders its pages with Flask templates.

## 6. Important production notes

- Render's free service filesystem is ephemeral. Owner-uploaded PG photos stored under `uploads/` can disappear after restart/redeploy. For permanent user uploads, configure Cloudinary or another object-storage service, or use a paid persistent disk and update the upload path.
- Keep Railway's public TCP proxy credentials only in Render's private environment variables and your local `.env`.
- The 456 seeded PG listings and reviews are marked as sample/demo data. Replace them with verified owner-provided listings before presenting them as real accommodations.
- Do not expose the admin password in frontend code, screenshots, or public documentation.
- Free hosting services may sleep or have cold starts; the first request can take longer.
