# BrandPulse AI — Brand Awareness Research & Analytics Platform

**Academic Project Title:**  
*"A Study on Brand Awareness of Selected Products Among College Students, with Special Reference to Generation Z."*

A full-stack, responsive research analytics web application built with **HTML5, CSS3, Vanilla JavaScript, Bootstrap 5, Chart.js, Python Flask, SQLAlchemy, and PostgreSQL**.

---

## Project Architecture

- **`frontend/`**: Static multi-page public research portal, 7-section multi-step survey wizard, and 10-page JWT-authenticated admin analytics dashboard (deployable on **Vercel**).
- **`backend/`**: Modular Python Flask REST API with Blueprints, SQLAlchemy ORM, Flask-Migrate, JWT authentication, rule-based statistical analytics, and formula-injection-safe CSV export (deployable on **Render** + **Render PostgreSQL**).

---

## 1. Local Installation

Clone or download the repository and open the `brand-awareness-project` directory:

```bash
cd brand-awareness-project
```

---

## 2. Python Virtual Environment Setup

Navigate to `backend/` and create a Python 3 virtual environment:

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment:

- **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  ```

---

## 3. Dependency Installation

```bash
pip install -r requirements.txt
```

---

## 4. PostgreSQL Configuration

1. Create a PostgreSQL database (for example, `brand_awareness_db`):
   ```sql
   CREATE DATABASE brand_awareness_db;
   ```
2. Copy `backend/.env.example` to `backend/.env` and configure your credentials:
   ```env
   FLASK_ENV=development
   SECRET_KEY=replace_with_a_long_random_secret
   JWT_SECRET_KEY=replace_with_a_different_long_random_secret
   DATABASE_URL=postgresql://username:password@localhost:5432/brand_awareness_db
   FRONTEND_URL=http://localhost:5500
   PORT=5000
   ADMIN_NAME=Research Administrator
   ADMIN_EMAIL=admin@brandresearch.edu
   ADMIN_PASSWORD=ReplaceWithStrongPassword
   ```
   > **Note:** In `development` mode, if `DATABASE_URL` is omitted, `app/config.py` falls back to a local SQLite file (`backend/instance/brand_awareness_dev.db`) for quick local testing. In `production` mode, `DATABASE_URL` is strictly required and both `postgres://` and `postgresql://` URLs are automatically normalized for `psycopg`.

---

## 5. Database Migration

Run Alembic migrations via Flask-Migrate to create all 7 relational tables (`admins`, `product_categories`, `brands`, `survey_questions`, `survey_responses`, `survey_answers`, `research_settings`):

```bash
cd backend
set FLASK_APP=run.py   # PowerShell: $env:FLASK_APP="run.py"
flask db upgrade
```

---

## 6. Admin Account & Initial Data Initialization

Seed the administrator account, the 6 product categories (35 brands), and the 7-section survey questionnaire:

```bash
python scripts/seed_admin.py
python scripts/seed_categories.py
python scripts/seed_questions.py
```

Or run all three together:

```bash
python scripts/seed_all.py
```

You can also pass explicit admin credentials when seeding:

```bash
python scripts/seed_admin.py --email admin@college.edu --password "StrongPassword123!" --name "Research Admin"
```

---

## 7. Running Flask Locally

```bash
cd backend
python run.py
```

The API server runs on `http://127.0.0.1:5000` (health check: `GET /api/health`).

---

## 8. Running the Frontend Locally

Serve `frontend/` with any static HTTP server (e.g., VS Code Live Server on port `5500` or Python's built-in HTTP server):

```bash
cd frontend
python -m http.server 5500
```

Open `http://127.0.0.1:5500/index.html` in your browser.  
`frontend/assets/js/config.js` automatically points to `http://127.0.0.1:5000` when accessed from `localhost` or `127.0.0.1`.

---

## 9. GitHub Repository Setup

```bash
git init
git add .
git commit -m "Initial commit: BrandPulse AI Brand Awareness Research Platform"
git branch -M main
git remote add origin https://github.com/<your-username>/brand-awareness-project.git
git push -u origin main
```

---

## 10. Render Deployment (Backend + PostgreSQL)

1. **Create Render PostgreSQL Database:**
   - In Render Dashboard, create a new **PostgreSQL** instance.
   - Copy its **Internal Database URL** (or External URL for local seeding).
2. **Create Render Web Service:**
   - Connect your GitHub repository.
   - Set **Root Directory** to `backend`.
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn run:app`
3. **Run Migrations & Seed Production Database:**
   - In the Render Web Service **Shell** (or using External DB URL locally):
     ```bash
     flask db upgrade
     python scripts/seed_all.py
     ```

---

## 11. Vercel Deployment (Static Frontend)

1. Update `PRODUCTION_API_URL` in `frontend/assets/js/config.js` to your deployed Render backend URL (for example, `https://your-service.onrender.com`).
2. In Vercel, import the GitHub repository.
3. Set **Root Directory** to `frontend`.
4. Set **Framework Preset** to `Other` (no build step required).
5. Deploy and copy your Vercel domain (e.g., `https://brandpulse-research.vercel.app`).
6. Add that Vercel URL to `FRONTEND_URL` in your Render backend environment variables so CORS allows browser requests.

---

## 12. Environment Variable Configuration

| Variable | Required | Description |
| --- | --- | --- |
| `FLASK_ENV` | Yes | `development` or `production` |
| `SECRET_KEY` | Yes | Flask session/signing secret |
| `JWT_SECRET_KEY` | Yes | JWT token signing key |
| `DATABASE_URL` | Prod | PostgreSQL connection string from Render |
| `FRONTEND_URL` | Yes | Allowed CORS origin(s), comma-separated |
| `PORT` | Render | Automatically injected by Render (`5000` locally) |
| `ADMIN_EMAIL` | Seed | Initial admin login email |
| `ADMIN_PASSWORD` | Seed | Initial admin password (never commit `.env`) |

---

## 13. Troubleshooting

- **CORS Error in Browser:** Ensure `FRONTEND_URL` on Render matches the exact origin (`https://your-site.vercel.app` with no trailing slash).
- **`postgres://` SQLAlchemy Error:** Handled automatically in `backend/app/config.py`, which rewrites `postgres://` to `postgresql+psycopg://`.
- **Admin Login Returns 401:** Confirm `scripts/seed_admin.py` ran against the target database and check `JWT_SECRET_KEY` consistency.
- **Survey Questions Not Appearing:** Run `python scripts/seed_categories.py` and `python scripts/seed_questions.py`.
- **Automated Findings Say "Insufficient data":** By design, rule-based findings require at least `min_sample_for_findings` (default `5`) responses; submit more surveys or adjust the threshold in **Admin → Settings**.

---

## Running Automated Backend Tests

```bash
cd backend
python -m unittest tests/test_api.py -v
```
