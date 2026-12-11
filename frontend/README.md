# Student Triage & Routing (PS-1) — Testing Frontend

Lightweight React + TypeScript + Vite frontend built solely for testing and verifying the Phase 1 FastAPI backend REST APIs (`backend/`).

> **Note**: This is a backend integration testing interface (plain CSS, no Tailwind CSS). It contains no external LLM API keys and never calls any LLM directly—all LLM interactions go through FastAPI.

---

## 1. Prerequisites

- **Node.js** 18+ (tested with Node v22.19.0 / npm 10.9.3)
- **Running FastAPI Backend** (`backend/`) with database migrated and seeded

---

## 2. Backend Startup Requirements

Ensure the FastAPI backend is running on port `8000` with CORS allowing `http://localhost:5173`:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
alembic upgrade head
python scripts/seed_all.py
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

---

## 3. Frontend Installation & Environment Configuration

```powershell
cd frontend
Copy-Item .env.example .env
npm install
```

`frontend/.env.example`:

```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

---

## 4. Running & Building the Frontend

Start the Vite development server:

```powershell
cd frontend
npm run dev
```

Open `http://localhost:5173`.

Build for production / run TypeScript checks:

```powershell
cd frontend
npm run build
```

---

## 5. Demo Login Credentials (`backend/scripts/seed_demo_users.py`)

| Role | University ID | Email | Password | Department |
|---|---|---|---|---|
| `STUDENT` | `STU-1001` | `alex.student@university.example.edu` | `DemoPassword123!` | — |
| `STUDENT` | `STU-1002` | `priya.student@university.example.edu` | `DemoPassword123!` | — |
| `DEPARTMENT_STAFF` | `STAFF-MH-01` | `counsellor.mh@university.example.edu` | `DemoPassword123!` | `MENTAL_HEALTH` |
| `DEPARTMENT_STAFF` | `STAFF-AC-01` | `advisor.academic@university.example.edu` | `DemoPassword123!` | `ACADEMIC_SUPPORT` |
| `DEPARTMENT_STAFF` | `STAFF-FA-01` | `officer.finance@university.example.edu` | `DemoPassword123!` | `FINANCIAL_AID` |
| `DEPARTMENT_STAFF` | `STAFF-SW-01` | `advisor.welfare@university.example.edu` | `DemoPassword123!` | `STUDENT_WELFARE` |
| `DEPARTMENT_STAFF` | `STAFF-ACC-01` | `specialist.access@university.example.edu` | `DemoPassword123!` | `ACCESSIBILITY` |
| `COORDINATOR` | `COORD-01` | `coordinator@university.example.edu` | `DemoPassword123!` | `STUDENT_WELFARE` |
| `ADMIN` | `ADMIN-01` | `admin@university.example.edu` | `AdminPassword123!` | — |

---

## 6. Integration Testing Instructions (19-Step Walkthrough)

1. Open `http://localhost:5173` and log in as **Student** `STU-1001` (`DemoPassword123!`).
2. Verify the Student Dashboard shows your details, previous chat sessions, and submitted cases.
3. Click **Start New Chat** to create a session (`POST /api/v1/chat/sessions`).
4. Enter a concern (e.g., `"I am struggling to afford my tuition fees this semester."`) and click **Send**.
5. Verify the assistant reply appears (with a **Mock LLM Provider** badge when `LLM_PROVIDER=mock`).
6. Verify structured triage results (`concern_category`, `urgency`, `requires_human_review`, `case_summary`).
7. Verify support recommendation cards show department name, service name, reason, eligibility, estimated waiting time, and next steps.
8. Update the concern in the **Update Your Concern & Request Fresh Recommendations** box (e.g., `"Actually it is urgent: I am having severe panic attacks and anxiety and failing my exam tomorrow."`) and click **Update Concern & Refresh Recommendations**.
9. Confirm fresh recommendations appear inside the same chat session (`MENTAL_HEALTH`, `HIGH` urgency, plus `ACADEMIC_SUPPORT`).
10. Click **Choose This Option** on Mental Health & Counselling, add optional notes, and click **Confirm & Submit Support Request**.
11. Note the generated unique `CASE-PS1-XXXXXX` reference.
12. Click **Open Case Details** to view the student-visible case tracker.
13. Click **Logout**, then log in as `STAFF-MH-01` (`DemoPassword123!`).
14. Open the case from the Mental Health Department Dashboard.
15. Add a `SHARED_DEPARTMENTS` update and test **Assign to Me**.
16. Update case status to `IN_PROGRESS` with a `STUDENT_VISIBLE` note.
17. Click **Logout**, then log in as **Coordinator** `COORD-01` (`DemoPassword123!`).
18. Open the same `CASE-PS1-XXXXXX` case and add `ACADEMIC_SUPPORT` under **Share Case with Another Department**.
19. Log out and log in as `STAFF-AC-01` (`DemoPassword123!`), confirm the **same** centralized case appears in Academic Support's dashboard, and post a `SHARED_DEPARTMENTS` update.

---

## 7. Backend Contract Note

- The backend exposes `GET /api/v1/admin/users` only to the `ADMIN` role (`backend/app/api/v1/admin.py`). `COORDINATOR` and `DEPARTMENT_STAFF` roles do not currently have a user-directory listing endpoint. Accordingly, the **Assign Case** panel in `CaseDetails.tsx` provides a one-click **Assign to Me** action (using the authenticated user's UUID from `/api/v1/auth/me`) plus a **Staff User UUID** input field.
