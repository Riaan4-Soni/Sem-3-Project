# Adaptive Academic Assessment & Exam Preparation Platform

Phase 1 shared Flask starter skeleton following [`docs/RULEBOOK.md`](docs/RULEBOOK.md).

## Quick Start (Windows PowerShell)

1. Make sure you have a **`.env`** file (NOT `.env.example`) containing:
   ```env
   SECRET_KEY=replace-with-a-random-secret
   DATABASE_URL=postgresql://user:pass@host-pooler.neon.tech/dbname?sslmode=require
   ```
   *(Never commit `.env` to GitHub!)*

2. Create a virtual environment and install packages:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. Seed demo data (safe to run multiple times):
   ```powershell
   python seed.py
   ```

4. Run the app:
   ```powershell
   python run.py
   ```
   Open `http://127.0.0.1:5000`.

## Demo Accounts (Created by `seed.py`)

| Role | Email | Password |
| :--- | :--- | :--- |
| Admin | `admin@demo.com` | `Admin@123` |
| Uploader | `uploader@demo.com` | `Upload@123` |
| Student 1 | `student1@demo.com` | `Student@123` |
| Student 2 | `student2@demo.com` | `Student@123` |

## Team Branches

- **Member 1 (`member1`):** `app/admin/`, `app/services/importer.py`, `app/templates/admin/`, `app/static/js/admin/`
- **Member 2 (`member2`):** `app/learning/`, `app/services/scoring.py`, `app/templates/learning/`, `app/static/js/learning/`
- **Member 3 (`member3`):** `app/community/`, `app/services/community.py`, `app/templates/community/`, `app/static/js/community/`

## Render Deployment Settings (Free Tier)

- **Python version:** `3.11.9` (`.python-version`)
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `gunicorn -k geventwebsocket.gunicorn.workers.GeventWebSocketWorker -w 1 "run:app"`
- **Environment Variables:** `SECRET_KEY`, `DATABASE_URL`
- **Tip:** No 24/7 pinger needed—just open the Render URL 2 minutes before presenting to wake it up.
