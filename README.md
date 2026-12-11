# Student Triage & Routing Platform (PS-1)

University Student Triage & Routing platform with a **FastAPI + Neon PostgreSQL** backend and a **React + TypeScript + Vite** frontend.

---

## Quick Setup After Cloning

### 1. Backend Setup (`backend/`)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend/.env` and set:
- `DATABASE_URL` — your Neon PostgreSQL pooled connection string (`postgresql+psycopg://...?sslmode=require`)
- `JWT_SECRET_KEY` — a random string of at least 32 characters

*(Ask the repository owner privately for the shared team `DATABASE_URL` if collaborating on the same Neon database.)*

Run migrations & initialize accounts (only needed once per database):

```powershell
alembic upgrade head
python scripts/seed_departments.py
python scripts/init_accounts.py
```

Start the FastAPI server:

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- Swagger API Docs: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

---

### 2. Frontend Setup (`frontend/`)

Open a new terminal:

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

Open `http://localhost:5173`.

---

## Documentation

- Backend Architecture: [backend/ARCHITECTURE.md](backend/ARCHITECTURE.md)
- Backend Guide: [backend/README.md](backend/README.md)
- Frontend Guide: [frontend/README.md](frontend/README.md)
