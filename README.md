# Student Triage & Routing Platform (PS-1)

A full-stack university **Student Triage & Routing** platform built with **FastAPI**, **Neon Serverless PostgreSQL**, **SQLAlchemy 2.x**, **Alembic**, and **React + TypeScript + Vite**.

Students describe their concerns once in a chat interface, receive structured AI triage and department recommendations, and submit **one centralized Support Case** (`CASE-PS1-XXXXXX`). Authorized support departments collaborate on that same centralized case without making the student repeat their story.

---

## Architecture Overview

```text
React + TypeScript + Vite (http://localhost:5173)
        │  REST / JSON + Bearer JWT
        ▼
FastAPI Backend (http://localhost:8000/api/v1)
        │  SQLAlchemy 2.x + Psycopg 3
        ▼
Neon Serverless PostgreSQL
```

- **Three Strict User Roles**: `STUDENT`, `DEPARTMENT_STAFF`, `ADMIN` (each with a dedicated login portal).
- **Centralized Multi-Department Cases**: Every confirmed request creates **one** `SupportCase` record (`CASE-PS1-XXXXXX`). Additional departments are linked to the same case via `case_departments` and `case_participants`—never duplicated.
- **Full Student Context for Authorized Staff**: Authorized departments viewing a case see **all chat sessions** created by that student (`student_chat_sessions`) so they understand the full context immediately.
- **Strict Privacy & Visibility**: Students only see their own sessions/cases and `STUDENT_VISIBLE` updates. `INTERNAL_DEPARTMENT` notes stay private to the authoring department. Unrelated departments receive `403 Forbidden`.

---

## Project Structure

```text
servicenow-hack/
├── README.md                  # Complete setup & walkthrough guide (this file)
├── .gitignore                 # Excludes .env, .venv/, node_modules/, dist/, *.db
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app, CORS, /health, Swagger /docs
│   │   ├── api/v1/            # auth, chat, triage, student_cases, department_cases, admin, notifications
│   │   ├── core/              # config (.env), database pooling, Argon2 & JWT security, exceptions
│   │   ├── integrations/llm/  # BaseLLMProvider, MockLLMProvider, HTTPExternalLLMProvider
│   │   ├── middleware/        # Request ID logging & safe JSON error handlers
│   │   ├── models/            # 16 SQLAlchemy 2.x tables + enums
│   │   ├── schemas/           # Pydantic v2 request/response contracts
│   │   └── services/          # Business logic & atomic DB transactions
│   ├── migrations/            # Alembic schema migrations
│   ├── scripts/               # seed_departments.py, init_accounts.py, verify_neon_integration.py
│   ├── tests/                 # 16 isolated Pytest tests
│   ├── .env.example           # Template environment variables
│   ├── ARCHITECTURE.md        # Detailed system & database architecture with Mermaid diagrams
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── components/        # Navbar, Sidebar, ProtectedRoute, StatusBadge, Loading, ErrorMessage
    │   ├── context/           # AuthContext (sessionStorage JWT + /auth/me verification)
    │   ├── pages/             # Login, SignUp, StudentDashboard, Chat, MyCases, CaseDetails,
    │   │                      # DepartmentDashboard, CoordinatorDashboard (Admin Cases), AdminDashboard
    │   ├── services/          # Axios client + auth, chat, triage, case, department, admin services
    │   └── types/             # TypeScript interfaces matching FastAPI schemas
    ├── .env.example
    └── package.json
```

---

## Prerequisites

- **Python** 3.11+ (tested on Python 3.14)
- **Node.js** 18+ and **npm** (tested on Node v22 / npm 10)
- **Neon PostgreSQL** connection string (get `backend/.env` or `DATABASE_URL` privately from your project teammate, or create your own free Neon database)

---

## Step-by-Step Setup & Running Locally

### Step 1: Clone the Repository

```powershell
git clone https://github.com/harishreddychilakala/servicenow-hack.git
cd servicenow-hack
```

### Step 2: Configure & Start the Backend (`backend/`)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `backend/.env` and set:
- `DATABASE_URL` — your Neon PostgreSQL connection string (`postgresql+psycopg://...` or `postgresql://...` with `?sslmode=require`)
- `JWT_SECRET_KEY` — any random secret string of at least 32 characters
- `LLM_PROVIDER=mock` — uses the built-in deterministic triage mock (or set `LLM_PROVIDER=http` with `LLM_API_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` for an external OpenAI-compatible LLM)

> **Database Migration & Seeding**:
> - If you are connecting to your **teammate's already-configured Neon database**, the tables, 5 departments, and initial Admin/Staff accounts already exist—skip straight to starting `uvicorn`.
> - If you created a **brand-new Neon database**, run:
>   ```powershell
>   alembic upgrade head
>   python scripts/seed_departments.py
>   python scripts/init_accounts.py --with-staff
>   ```
>   Save the generated Admin and Department Staff credentials printed once in the terminal!

Start the FastAPI backend server:

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Verify the backend is healthy:
- Health Check: `http://localhost:8000/health` (should return `{"status": "ok", "database": "ok"}`)
- Interactive Swagger API Docs: `http://localhost:8000/docs`

### Step 3: Configure & Start the Frontend (`frontend/`)

Open a **second terminal**:

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

*(Note: `frontend/.env.example` points to `http://localhost:8000/api/v1`, which is also the default fallback if `.env` is omitted.)*

Open the website in your browser:
- **Frontend URL**: `http://localhost:5173`

---

## Complete Website Walkthrough (Every Page & Option)

### 1. Entry Portals (Role-Separated Login & Student Sign Up)

| Portal URL | Who Uses It | Notes |
|---|---|---|
| `http://localhost:5173/signup` | **New Students** | Public registration (`Full Name`, `Email`, `Student ID`, `Password`, `Confirm Password`). Always creates a `STUDENT` account in Neon. |
| `http://localhost:5173/login/student` | **Students** | Sign in with Email or Student ID + Password. Links to `/signup`. |
| `http://localhost:5173/login/staff` | **Department Staff** | Sign in with Staff Login ID or Email + Password. No public signup. |
| `http://localhost:5173/login/admin` | **Administrators** | Sign in with Admin Login ID or Email + Password. No public signup. |

Logging in through the wrong role portal (e.g. a Student attempting to log into `/login/admin`) is blocked on the backend with `403 Forbidden`.

---

### 2. Student Workflow (`STUDENT`)

1. **Sign Up & Login**:
   - Register on `/signup` -> redirected to `/login/student` -> sign in -> lands on **Student Dashboard** (`/student/dashboard`).
2. **Student Dashboard (`/student/dashboard`)**:
   - View your account info (`University ID`, `Email`, `Auth Provider`).
   - Click **Start New Chat** to open a new triage conversation.
   - View **Previous Chat Sessions** (with **Resume** and **Delete** buttons) and **My Support Cases** with live statuses.
3. **Triage Chat (`/student/chat`)**:
   - **Chat History Sidebar**: Switch between multiple chat sessions (automatically restores messages and each chat's latest triage recommendations), start a new chat, or delete any chat with the trash icon.
   - **Send a Message**: Describe your concern (e.g., mental stress, exam deadlines, tuition fees, housing, or accessibility). FastAPI saves the message and calls the configured LLM provider.
   - **Structured Triage Results**: Displays `Concern Category`, `Urgency` (`LOW`, `MEDIUM`, `HIGH`), `Human Review Flagged` (automatic on `HIGH` urgency), `Case Summary`, and `Recommended Department`.
   - **Update Concern in Same Session**: Edit your concern in **Update Your Concern & Request Fresh Recommendations** and re-analyze without losing your chat session.
   - **Recommendation Cards**: Review `Department Name`, `Service Name`, `Reason`, `Eligibility`, `Estimated Waiting Time`, and `Next Steps`. Click **Choose This Option** on the department you want.
   - **Explicit Confirmation -> Case Reference**: Add optional notes and click **Confirm & Submit Support Request**. The backend creates **one** centralized Support Case and returns a unique reference like `CASE-PS1-8F29A1`.
4. **My Support Cases (`/student/cases`) & Case Details (`/cases/:caseReference`)**:
   - Track all your submitted cases, participating departments, and `STUDENT_VISIBLE` progress updates. Internal department notes are never visible to students.

---

### 3. Department Staff Workflow (`DEPARTMENT_STAFF`)

1. **Department Dashboard (`/department/dashboard`)**:
   - Displays your assigned department membership and summary counters (`Accessible Cases`, `New / Review`, `In Progress`, `High Urgency`, `Resolved / Closed`).
   - Filter cases by **Department**, **Case Status**, **Urgency** (`HIGH`, `MEDIUM`, `LOW`), or **Overdue only**.
   - Staff can only see cases belonging to their authorized department(s) or explicit case participation (`403` otherwise).
2. **Case Details & Collaboration (`/cases/:caseReference`)**:
   - **Student Chat History & Full Context**: Displays **all chat sessions** created by that student (`Case-Originating Chat` + `Additional Student Chat` sessions with every message) so staff immediately understand the student's complete situation.
   - **Add Case Update**: Post updates with explicit visibility:
     - `SHARED_DEPARTMENTS`: Visible to all authorized participating departments and Admin.
     - `INTERNAL_DEPARTMENT`: Private to your own department (and Admin).
     - `STUDENT_VISIBLE`: Visible to the student, participating departments, and Admin.
   - **Update Case Status**: Choose from `IN_PROGRESS`, `WAITING_FOR_STUDENT`, `RESOLVED`, or `CLOSED` with optional transition notes and visibility.
   - **Assign Case**: Click **Assign to Me** or assign by Staff User UUID.
   - **Share Case with Another Department**: Select another department (`MENTAL_HEALTH`, `ACADEMIC_SUPPORT`, `FINANCIAL_AID`, `STUDENT_WELFARE`, `ACCESSIBILITY`, etc.) and enter a sharing reason. Both departments now collaborate on the **same** centralized case record.

---

### 4. Admin Workflow (`ADMIN`)

1. **Admin & Staff Management (`/admin/dashboard`)**:
   - View platform summary stats (`Total Support Cases`, `Overdue Cases`, `Department Staff`, `Registered Students`, `Active Departments`).
   - **Create Department Staff Account**: Enter `Staff Full Name`, `Unique Login ID`, `University Email`, `Department Assignment`, optional `Role Title`, `Department Lead` toggle, and optional `Initial Password` (leave blank to auto-generate a secure temporary password displayed once on creation).
   - **Users Management Table**: View all accounts and click **Activate / Deactivate** to enable or disable access.
   - **Departments & Routing Rules**: Inspect active departments, wait times, and priority-ordered routing rules.
2. **All Support Cases (`/admin/cases`) & Department View (`/department/dashboard`)**:
   - View incoming cases across **all** departments, filter by department/status/urgency/overdue, assign cases to staff, coordinate multi-department sharing, and reopen `CLOSED` cases if needed.

---

## Seeded Support Departments

| Code | Display Name |
|---|---|
| `MENTAL_HEALTH` | Mental Health & Counselling |
| `ACADEMIC_SUPPORT` | Academic Support |
| `FINANCIAL_AID` | Financial Aid & Assistance |
| `STUDENT_WELFARE` | Student Welfare & Personal Support |
| `ACCESSIBILITY` | Accessibility & Inclusion |

Admins can add more departments dynamically via `/api/v1/admin/departments` without modifying application code.

---

## REST API Reference (`/api/v1`)

Full interactive schemas and test execution are available at `http://localhost:8000/docs`:

- **Auth**: `POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `POST /auth/logout`
- **Chat**: `POST /chat/sessions`, `GET /chat/sessions`, `GET /chat/sessions/{session_id}`, `DELETE /chat/sessions/{session_id}`, `POST /chat/sessions/{session_id}/messages`, `GET /chat/sessions/{session_id}/messages`
- **Triage**: `POST /triage/analyze`, `GET /triage/{assessment_id}`, `GET /triage/{assessment_id}/recommendations`
- **Student Cases**: `POST /chat/sessions/{session_id}/support-cases`, `GET /student/cases`, `GET /student/cases/{case_reference}`
- **Department Dashboards & Sharing**: `GET /departments`, `GET /departments/me/cases`, `GET /departments/{department_code}/cases`, `GET /departments/me/cases/{case_reference}`, `POST /departments/me/cases/{case_reference}/assign`, `POST /departments/me/cases/{case_reference}/updates`, `PATCH /departments/me/cases/{case_reference}/status`, `POST /departments/me/cases/{case_reference}/participants`
- **Notifications**: `GET /notifications`, `PATCH /notifications/{notification_id}/read`
- **Admin**: `GET/POST /admin/departments`, `PATCH /admin/departments/{id}`, `POST /admin/departments/{id}/services`, `POST /admin/departments/{id}/memberships`, `GET/POST /admin/routing-rules`, `GET/POST /admin/users`, `POST /admin/staff`, `PATCH /admin/users/{id}/activation`, `GET /admin/reports/summary`

---

## Running Tests & Verification

```powershell
# 1. Backend isolated unit & API tests (in-memory SQLite, never modifies Neon)
cd backend
.\.venv\Scripts\pytest.exe

# 2. Live Neon PostgreSQL end-to-end integration check (cleans up its synthetic test data)
.\.venv\Scripts\python.exe scripts/verify_neon_integration.py

# 3. Frontend TypeScript check & production build
cd ..\frontend
npm run build
```

---

## Additional Documentation

- [backend/ARCHITECTURE.md](backend/ARCHITECTURE.md) — Full technical architecture, security model, ER diagram, and Mermaid flows
- [backend/README.md](backend/README.md) — Backend commands and Neon details
- [frontend/README.md](frontend/README.md) — Frontend structure and integration testing checklist
