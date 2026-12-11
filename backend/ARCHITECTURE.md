# Student Triage & Routing Platform (PS-1) — Backend Architecture

> **Scope & Status**: This document describes the **implemented Phase 1 Python/FastAPI backend** located in `backend/`. A separate React + TypeScript + Vite frontend, university Single Sign-On (SSO), live external LLM verification, and Neon PostgreSQL cloud integration testing are **planned future phases** and are explicitly separated from currently implemented components.

---

## 1. Project Overview

### What the System Does
The **Student Triage & Routing Platform (PS-1)** provides a RESTful backend that guides university students from describing an open-ended personal, academic, financial, accessibility, or welfare concern in a conversational interface to receiving structured support recommendations and submitting **one centralized Support Case** tracked across all relevant university support departments.

### Problem It Solves
Students experiencing interconnected difficulties (for example, acute anxiety alongside missed exams or financial hardship) often have to retell their story separately to multiple campus offices. This platform eliminates repeated explanations by:
1. Capturing the student's concern once in a private chat session.
2. Using an external LLM integration plus database-driven university routing rules to classify the concern, assess urgency, and recommend appropriate departments and services.
3. Creating **one centralized Support Case** (`CASE-PS1-XXXXXX`) when the student confirms submission, allowing multiple authorized departments to collaborate on that same record while enforcing strict data-minimization and note-visibility boundaries.

### Primary Users
| Role (`UserRole`) | Description |
|---|---|
| `STUDENT` | Logs in, manages personal chat sessions, runs/updates triage analysis, confirms submission of support cases, and tracks case progress and notifications. |
| `DEPARTMENT_STAFF` | Views and works on cases belonging to their authorized department(s) or explicit case participation, adds internal/shared/student-visible updates, and updates case status. |
| `COORDINATOR` | Monitors incoming, high-urgency, and overdue cases across departments, assigns cases to staff, coordinates multi-department participation, and views summary reports. |
| `ADMIN` | Manages users and account activation, creates/updates departments, services, and memberships, configures routing rules, and views administrative summary reports. |

### Overall Backend Responsibilities
- Authenticate users locally (with clean separation for future university SSO) and enforce JWT + role + department + ownership authorization.
- Persist student chat conversations and invoke a replaceable external LLM provider interface.
- Validate, normalize, and override/escalate LLM outputs using PostgreSQL-backed routing rules and department catalogs.
- Atomically create centralized support cases, unique case references, multi-department links, assignments, activity timelines, notifications, and audit logs.
- Expose OpenAPI/Swagger-documented REST endpoints for future React frontend integration.

---

## 2. Technology Stack

| Technology | Version / Spec (`requirements.txt`) | Purpose in Backend |
|---|---|---|
| **Python** | 3.11+ (verified locally on 3.14.0) | Core runtime language. |
| **FastAPI** | `>=0.115.6` | REST API framework, dependency injection, OpenAPI/Swagger (`/docs`, `/redoc`). |
| **PostgreSQL / Neon** | PostgreSQL (via `psycopg[binary]>=3.2.3`) | Primary relational database; Neon PostgreSQL supported via `DATABASE_URL` (`sslmode=require`). |
| **SQLAlchemy** | `>=2.0.36` (2.x ORM) | Declarative ORM models, relationships, indexes, unique constraints, and transactions. |
| **Pydantic & pydantic-settings** | `>=2.10.3` / `>=2.7.0` | Request/response schemas, strict LLM JSON validation, and `.env` configuration. |
| **Alembic** | `>=1.14.0` | Schema versioning and database migrations (`migrations/`). |
| **PyJWT** | `>=2.10.1` | Stateless HS256 JWT access token generation and verification (`sub`, `role`, `jti`, `iat`, `exp`). |
| **Argon2 (`argon2-cffi`)** | `>=23.1.0` | Memory-hard Argon2id password hashing and verification. |
| **HTTPX** | `>=0.28.1` | Synchronous HTTP client for `HTTPExternalLLMProvider` and FastAPI `TestClient`. |
| **Uvicorn** | `>=0.34.0` | ASGI server hosting the FastAPI application. |
| **Pytest** | `>=8.3.4` | Automated unit, integration, and end-to-end API test suite. |
| **Docker & Docker Compose** | `Dockerfile`, `docker-compose.yml` | Containerized API packaging and optional local PostgreSQL orchestration. |

---

## 3. High-Level System Architecture

The diagram below distinguishes the **planned frontend** (dashed boundary) from the **implemented backend layers** and external dependencies.

```mermaid
flowchart TB
    Users["Users: Student / Department Staff / Coordinator / Admin"]
    Frontend["Future React + TypeScript + Vite Frontend (Planned - Phase 2)"]

    subgraph Backend["Implemented FastAPI Backend (backend/)"]
        API["FastAPI REST API (/api/v1, /docs, /health)"]
        MW["Middleware: RequestContextMiddleware + Error Handlers + CORS"]
        Auth["Auth & RBAC Layer (deps.py, security.py, JWT + Revocation Check)"]

        subgraph Services["Backend Service Layer (app/services/)"]
            AuthSvc["Auth & Audit Services"]
            ChatSvc["Chat Service"]
            TriageSvc["Triage Service"]
            RecSvc["Recommendation Service"]
            CaseSvc["Case Management Service"]
            AssignSvc["Assignment Service"]
            NotifSvc["Notification Service"]
            AdminSvc["Admin Service"]
        end

        LLMFactory["LLM Provider Abstraction & Factory (app/integrations/llm/)"]
    end

    ExtLLM["External LLM API (OpenAI-Compatible HTTP Endpoint or Mock Provider)"]
    DB[("PostgreSQL / Neon Database (16 Tables via SQLAlchemy 2.x)")]

    Users --> Frontend
    Frontend -. "Planned REST/JSON over HTTPS" .-> API
    API --> MW --> Auth
    Auth --> AuthSvc
    Auth --> ChatSvc
    Auth --> TriageSvc
    Auth --> CaseSvc
    Auth --> AssignSvc
    Auth --> NotifSvc
    Auth --> AdminSvc

    ChatSvc --> LLMFactory
    TriageSvc --> LLMFactory
    TriageSvc --> RecSvc
    CaseSvc --> NotifSvc
    AssignSvc --> NotifSvc

    LLMFactory -->|"HTTPExternalLLMProvider / MockLLMProvider"| ExtLLM
    Services --> DB
```

---

## 4. Backend Folder Structure

```text
backend/
├── .dockerignore
├── .env.example
├── Dockerfile
├── README.md
├── alembic.ini
├── docker-compose.yml
├── pytest.ini
├── requirements.txt
├── app/
│   ├── main.py
│   ├── api/
│   │   ├── deps.py
│   │   └── v1/
│   │       ├── admin.py
│   │       ├── auth.py
│   │       ├── chat.py
│   │       ├── department_cases.py
│   │       ├── notifications.py
│   │       ├── router.py
│   │       ├── student_cases.py
│   │       └── triage.py
│   ├── core/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── exceptions.py
│   │   ├── logging.py
│   │   └── security.py
│   ├── integrations/
│   │   └── llm/
│   │       ├── base.py
│   │       ├── factory.py
│   │       ├── http_provider.py
│   │       └── mock_provider.py
│   ├── middleware/
│   │   ├── error_handler.py
│   │   └── request_context.py
│   ├── models/
│   │   ├── audit_log.py
│   │   ├── case_activity.py
│   │   ├── chat.py
│   │   ├── department.py
│   │   ├── enums.py
│   │   ├── mixins.py
│   │   ├── notification.py
│   │   ├── support_case.py
│   │   ├── triage.py
│   │   └── user.py
│   ├── schemas/
│   │   ├── auth.py
│   │   ├── chat.py
│   │   ├── common.py
│   │   ├── department.py
│   │   ├── support_case.py
│   │   └── triage.py
│   └── services/
│       ├── admin_service.py
│       ├── assignment_service.py
│       ├── audit_service.py
│       ├── auth_service.py
│       ├── case_service.py
│       ├── chat_service.py
│       ├── notification_service.py
│       ├── recommendation_service.py
│       └── triage_service.py
├── migrations/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 70cef82f6a4a_initial_schema.py
├── scripts/
│   ├── seed_all.py
│   ├── seed_demo_users.py
│   └── seed_departments.py
└── tests/
    ├── conftest.py
    ├── test_admin_and_e2e.py
    ├── test_api_docs_and_filters.py
    ├── test_auth.py
    ├── test_cases_and_sharing.py
    └── test_chat_triage.py
```

### Module Responsibilities

- **`app/main.py`**: Application factory (`create_app()`), configures logging, restricted CORS, `RequestContextMiddleware`, exception handlers, `/api/v1` router, Swagger `/docs`, and `/health`.
- **`app/core/`**:
  - `config.py`: `Settings` (`BaseSettings`) normalizing `postgres://`/`postgresql://` URLs to `postgresql+psycopg://` and parsing `CORS_ORIGINS`.
  - `database.py`: SQLAlchemy `Base`, `_build_engine()` (with SQLite FK pragma support for tests and connection pooling for PostgreSQL), `SessionLocal`, and `get_db()`.
  - `security.py`: Argon2 `hash_password()` / `verify_password()` and PyJWT `create_access_token()` / `decode_access_token()`.
  - `exceptions.py`: Typed HTTP error hierarchy (`AppError`, `AuthenticationError`, `PermissionDeniedError`, `NotFoundError`, `ConflictError`, `ValidationAppError`).
  - `logging.py`: Configures stdout logging at `INFO`/`DEBUG` while reducing SQLAlchemy engine noise.
- **`app/api/`**:
  - `deps.py`: `get_token_context()`, `get_current_user()`, `require_roles(*allowed_roles)`, and `get_llm()`.
  - `v1/`: Thin REST route handlers delegating business logic to `app/services/`.
- **`app/integrations/llm/`**: Replaceable external LLM provider interface (`base.py`), development mock (`mock_provider.py`), OpenAI-compatible HTTP client (`http_provider.py`), and environment-based selector (`factory.py`).
- **`app/middleware/`**: `RequestContextMiddleware` (adds `X-Request-ID` and logs method/path/status/latency without request bodies) and `register_exception_handlers()` (uniform JSON error responses).
- **`app/models/`**: SQLAlchemy 2.x ORM definitions across 16 database tables plus Python `StrEnum` definitions in `enums.py` and `TimestampMixin` in `mixins.py`.
- **`app/schemas/`**: Pydantic v2 validation and serialization contracts separating internal ORM entities from API payloads.
- **`app/services/`**: Transactional domain services implementing auth, auditing, chat, triage, recommendations, centralized cases, assignments, notifications, and admin management.
- **`migrations/`**: Alembic environment (`env.py`) and initial schema revision `70cef82f6a4a_initial_schema.py`.
- **`scripts/`**: Idempotent CLI seeders for the 5 default departments, services, routing rules, and 9 demo accounts.
- **`tests/`**: Pytest fixture setup (`conftest.py`) and 14 API/end-to-end tests.

---

## 5. Authentication Architecture

### Implementation Details
1. **Student & Staff Login (`POST /api/v1/auth/login`)**:
   - `authenticate_local_user()` accepts `identifier` (case-insensitive match against `users.email` or `users.university_id`) and `password`.
   - Enforces `user.auth_provider == "local"`, cleanly isolating local prototype credential auth from future university SSO (`"sso"`).
   - Rejects deactivated accounts (`is_active == False`) with `401` and records `AUTH_LOGIN_BLOCKED_INACTIVE` in `audit_logs`.
2. **Argon2 Password Hashing & Verification**:
   - Passwords are hashed and verified via `argon2.PasswordHasher()` (`Argon2id`) in `app/core/security.py`. `verify_password()` safely catches `VerifyMismatchError` and `InvalidHashError`.
3. **JWT Creation**:
   - `create_access_token()` signs an HS256 JWT containing **only minimal essential claims**:
     - `sub`: User UUID
     - `role`: `UserRole` string
     - `jti`: Unique token UUID (used for revocation)
     - `iat`: Issued-at timestamp
     - `exp`: Expiration timestamp (`JWT_ACCESS_TOKEN_EXPIRE_MINUTES`)
   - Student concerns, mental-health details, and support case records are **never** embedded in JWTs.
4. **JWT Validation**:
   - `get_token_context()` extracts the Bearer token, verifies signature and required claims (`sub`, `role`, `exp`, `jti`), queries `revoked_tokens` via `is_token_revoked()`, and verifies the user still exists and has `is_active == True`.
5. **Role-Based Authorization**:
   - `require_roles(*allowed_roles)` enforces role restrictions (`STUDENT`, `DEPARTMENT_STAFF`, `COORDINATOR`, `ADMIN`) at the route dependency level, returning `403 PermissionDeniedError` on mismatch.
6. **Token Revocation on Logout (`POST /api/v1/auth/logout`)**:
   - `revoke_access_token()` inserts the token's `jti`, `user_id`, and `expires_at` into `revoked_tokens` and records an `AUTH_LOGOUT` audit event. Subsequent requests using that token fail with `401`.
7. **Department-Level Permissions**:
   - Staff access to cases is governed by `_authorize_staff_or_coordinator()` in `app/services/case_service.py`: `DEPARTMENT_STAFF` users may only access a case if their active `DepartmentMembership` matches a linked department in `case_departments`, they are an active `CaseParticipant`, or they are `assigned_staff_id` on the case. `COORDINATOR` and `ADMIN` roles have cross-department coordination/oversight scope.

### Authentication Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    actor User as Student or Staff
    participant API as FastAPI (/api/v1/auth)
    participant AuthSvc as auth_service.py
    participant Sec as security.py (Argon2 & PyJWT)
    participant DB as PostgreSQL (users, revoked_tokens, audit_logs)

    User->>API: POST /api/v1/auth/login (identifier, password)
    API->>AuthSvc: authenticate_local_user(payload)
    AuthSvc->>DB: SELECT User WHERE lower(email)=id OR lower(university_id)=id
    DB-->>AuthSvc: User record (auth_provider, is_active, password_hash)
    AuthSvc->>Sec: verify_password(password, user.password_hash)
    Sec-->>AuthSvc: true
    AuthSvc->>Sec: create_access_token(user.id, user.role)
    Sec-->>AuthSvc: JWT (sub, role, jti, iat, exp)
    AuthSvc->>DB: UPDATE last_login_at + INSERT audit_logs (AUTH_LOGIN_SUCCESS)
    AuthSvc-->>API: TokenResponse (access_token, user + departments)
    API-->>User: 200 OK

    Note over User,DB: Subsequent Authenticated Request & Logout
    User->>API: GET /api/v1/auth/me (Authorization: Bearer JWT)
    API->>Sec: decode_access_token(JWT)
    API->>DB: SELECT revoked_tokens WHERE jti=... AND SELECT users WHERE id=sub
    DB-->>API: Not revoked, user.is_active == true
    API-->>User: 200 OK (UserRead)

    User->>API: POST /api/v1/auth/logout (Authorization: Bearer JWT)
    API->>DB: INSERT revoked_tokens (jti, user_id, expires_at) + audit_logs
    API-->>User: 200 OK ("Successfully logged out.")
```

---

## 6. Chat and External LLM Integration

> **Important Architectural Boundary**: The LLM is strictly an **external service**. This backend does not train, fine-tune, or host any language model.

### Component Breakdown (`app/integrations/llm/`)
- **`BaseLLMProvider` (`base.py`)**: Abstract base class defining `SYSTEM_INSTRUCTIONS` (explicitly prohibiting medical or mental-health diagnosis) and `analyze_concern(payload: LLMAnalyzeInput) -> LLMProviderResult`.
- **`MockLLMProvider` (`mock_provider.py`)**: Deterministic local development provider (`provider_name = "mock"`, `is_mock = True`). Uses weighted keyword scoring (giving `latest_message` 2x weight over recent `conversation_history`) and explicitly prefixes replies with `[Mock Development Provider]` so mock outputs are never mistaken for live LLM responses.
- **`HTTPExternalLLMProvider` (`http_provider.py`)**: Sends requests via `httpx.Client` (with `LLM_TIMEOUT_SECONDS`) to `{LLM_API_BASE_URL}/chat/completions` using `Authorization: Bearer {LLM_API_KEY}`, `model = LLM_MODEL`, `temperature = 0.2`, and `response_format = {"type": "json_object"}`.
- **Factory (`factory.py`)**: `get_llm_provider()` inspects `LLM_PROVIDER`: `"http"` selects `HTTPExternalLLMProvider`; any other value defaults to `MockLLMProvider`.
- **Configuration (`.env`)**: Controlled via `LLM_PROVIDER`, `LLM_API_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, and `LLM_TIMEOUT_SECONDS`.

### Conversation History, Prompting & Validation
1. **History Retrieval**: `chat_service.py` and `triage_service.py` pass up to the last 10 `ChatMessage` rows (`sender_type`, `content`) alongside active `Department.code` values from the database.
2. **Prompt Construction**: `HTTPExternalLLMProvider` builds a chat-completions payload starting with `SYSTEM_INSTRUCTIONS` + valid `available_department_codes` + required JSON keys, followed by the prior conversation turns (mapped to `user`/`assistant`) and `latest_message`.
3. **Structured Validation**: Raw JSON from the external endpoint is parsed and validated through Pydantic v2 `LLMStructuredResponse`.
4. **Error Handling & Safe Fallback**: HTTP errors, timeouts, unconfigured credentials, or invalid JSON/schema errors raise `LLMProviderUnavailableError`. Both `chat_service` and `triage_service` catch this and invoke `build_safe_fallback_result()`, returning `is_fallback = True`, `concern_category = OTHER`, `urgency = MEDIUM`, `suggested_department_code = "STUDENT_WELFARE"`, `requires_human_review = True`, and a retryable message for the student.

### Expected Structured LLM Response Fields (`LLMStructuredResponse`)

| Field | Type | Constraints / Values |
|---|---|---|
| `student_reply` | `str` | Non-empty empathetic response (no clinical diagnosis). |
| `concern_category` | `ConcernCategory` | `MENTAL_HEALTH`, `ACADEMIC_SUPPORT`, `FINANCIAL_AID`, `STUDENT_WELFARE`, `ACCESSIBILITY`, `OTHER`. |
| `urgency` | `UrgencyLevel` | `LOW`, `MEDIUM`, `HIGH`. |
| `suggested_department_code` | `str` | Normalized uppercase department code (validated later against DB). |
| `recommendation_reason` | `str` | Rationale for the suggested routing. |
| `case_summary` | `str` | Concise summary of the student's concern. |
| `requires_human_review` | `bool` | Flag indicating manual coordinator/staff review is needed. |
| `recommended_next_steps` | `list[str]` | Actionable non-clinical next steps for the student. |

### Chat & External LLM Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    actor Student
    participant ChatAPI as FastAPI (/api/v1/chat & /triage)
    participant Svc as chat_service / triage_service
    participant LLM as LLM Provider (Mock or HTTPExternal)
    participant Ext as External LLM Endpoint
    participant DB as PostgreSQL

    Student->>ChatAPI: POST /chat/sessions/{id}/messages (content)
    ChatAPI->>Svc: post_message_and_get_assistant_reply()
    Svc->>DB: Verify session.student_id == Student.id & INSERT STUDENT message
    Svc->>DB: Load last 10 messages + active Department codes
    Svc->>LLM: analyze_concern(LLMAnalyzeInput)
    alt LLM_PROVIDER == "http"
        LLM->>Ext: POST /chat/completions (system prompt + history + latest_message)
        alt Valid JSON response
            Ext-->>LLM: JSON payload
            LLM->>LLM: Validate LLMStructuredResponse (Pydantic)
        else Timeout / HTTP / Validation failure
            LLM--xSvc: Raise LLMProviderUnavailableError
            Svc->>Svc: build_safe_fallback_result (is_fallback=true, requires_human_review=true)
        end
    else LLM_PROVIDER == "mock"
        LLM-->>Svc: Deterministic Mock result (is_mock=true)
    end
    Svc->>DB: INSERT ASSISTANT message (with provider metadata) & update session summary
    Svc-->>ChatAPI: ChatMessageExchangeResponse
    ChatAPI-->>Student: 201 Created
```

---

## 7. Triage and Recommendation Architecture

Located in `app/services/triage_service.py` and `app/services/recommendation_service.py`, triage operates independently of raw chat storage and **never blindly trusts model-generated departments or urgency levels**:

1. **Concern Input / In-Session Update**: `POST /api/v1/triage/analyze` accepts `session_id` and optional `concern_text`. If `concern_text` is provided and differs from the last student message, it appends a new `ChatMessage` (`metadata_json={"source": "triage_update"}`), allowing students to refine their concern and regenerate recommendations without starting a new session.
2. **Database Routing Rules (`_select_matching_rule`)**: Active `RoutingRule` records matching `concern_category` are evaluated in ascending `priority` order against `min_urgency` (`LOW < MEDIUM < HIGH`) and optional `keywords`.
3. **Urgency Escalation & Human Review Enforcement**:
   - If the matched rule defines `escalate_to_urgency`, `final_urgency` is raised to `max(llm_urgency, rule.escalate_to_urgency)`.
   - `requires_human_review` is forced `True` whenever `final_urgency == HIGH`, `rule.force_human_review == True`, or the LLM/fallback set it `True`.
4. **Department Validation (`_resolve_target_department`)**:
   - Uses the matched active rule's `target_department` if present; otherwise verifies `suggested_department_code` against active `departments` in PostgreSQL; otherwise falls back to the category-named department, `STUDENT_WELFARE`, or the first active department.
5. **Secondary Department & Recommendation Generation (`build_recommendations`)**:
   - Combines `rule.secondary_department_codes` with multi-concern keyword overlap detection (`_detect_secondary_departments`) to surface secondary departments alongside the primary one.
   - Queries `Department` and `DepartmentService` rows to populate `department_id`, `department_name`, `service_name`, `recommendation_reason`, `eligibility_info`, `estimated_waiting_time`, `next_steps`, and `is_primary`.
6. **Traceability**: Persists each `TriageAssessment` with timestamp, `recommendations_snapshot`, and `raw_llm_payload`.

### Triage & Recommendation Flowchart

```mermaid
flowchart TD
    Start["POST /api/v1/triage/analyze (session_id, optional concern_text)"] --> CheckOwn{"Session exists and owned by student?"}
    CheckOwn -- "No" --> Err403["404 Not Found / 403 Permission Denied"]
    CheckOwn -- "Yes" --> ResolveText["Use concern_text (append msg if updated) or latest STUDENT message"]
    ResolveText --> CallLLM["Invoke BaseLLMProvider.analyze_concern()"]
    CallLLM --> LLMOk{"External LLM succeeded & Pydantic valid?"}
    LLMOk -- "No" --> Fallback["build_safe_fallback_result (OTHER, MEDIUM, STUDENT_WELFARE, is_fallback=true)"]
    LLMOk -- "Yes" --> ValidOut["Validated LLMStructuredResponse"]
    Fallback --> MatchRule
    ValidOut --> MatchRule["Query active RoutingRules by concern_category (ORDER BY priority ASC)"]
    MatchRule --> ApplyEsc["Apply rule.escalate_to_urgency & force requires_human_review if HIGH"]
    ApplyEsc --> ResolveDept["Resolve active target Department from rule -> LLM code -> category/STUDENT_WELFARE fallback"]
    ResolveDept --> DetectSec["Detect secondary departments (rule + cross-concern keyword overlap)"]
    DetectSec --> BuildRecs["Query Department & DepartmentService for eligibility + wait times"]
    BuildRecs --> Save["Persist TriageAssessment + recommendations_snapshot in DB"]
    Save --> Return["Return TriageAssessmentRead (200 OK)"]
```

---

## 8. Department Architecture

### Initial Seeded Departments (`scripts/seed_departments.py`)

| # | Code | Display Name | Default Wait Time | Seeded Services |
|---|---|---|---|---|
| 01 | `MENTAL_HEALTH` | Mental Health & Counselling | 1-2 business days (same-day triage for urgent) | Wellbeing Intake & Short-Term Counselling; Urgent Wellbeing Escalation |
| 02 | `ACADEMIC_SUPPORT` | Academic Support | 1-3 business days | Academic Advising & Extenuating Circumstances; Peer Tutoring & Study Skills Coaching |
| 03 | `FINANCIAL_AID` | Financial Aid & Assistance | 2-3 business days | Emergency Hardship Grant Assessment; Tuition & Fee Payment Plan Advising |
| 04 | `STUDENT_WELFARE` | Student Welfare & Personal Support | 1-2 business days | Student Welfare Case Coordination; Accommodation & Safety Support |
| 05 | `ACCESSIBILITY` | Accessibility & Inclusion | 2-4 business days | Individual Learning & Exam Adjustments; Assistive Technology Consultation |

### Configuration, Memberships, Services & Dynamic Extensibility
- **Database-Backed Configuration**: Departments, their services (`department_services`), staff memberships (`department_memberships`), and routing rules (`routing_rules`) live in PostgreSQL rather than application code.
- **Admin Extensibility**: Admins can add new departments via `POST /api/v1/admin/departments`, update waiting times/eligibility via `PATCH /api/v1/admin/departments/{department_id}`, add services/memberships, and bind `RoutingRule` records without changing code or redeploying (verified in `test_admin_department_routing_rules_and_user_lifecycle` with a dynamically created `CAREER_SERVICES` department).
- **Dashboard APIs**:
  - `GET /api/v1/departments/me/cases` returns cases scoped to the authenticated staff member's departments (or all departments for coordinators/admins), with `status`, `urgency`, `department_code`, and `overdue_only` filters.
  - `GET /api/v1/departments/{department_code}/cases` serves department-specific dashboards dynamically for any configured department code while rejecting `DEPARTMENT_STAFF` who do not belong to `department_code` (`403`).

---

## 9. Centralized Support Case Architecture

### JWT Authentication Token vs. Support Case Reference

| Aspect | JWT Authentication Token | Support Case Reference (`CASE-PS1-XXXXXX`) |
|---|---|---|
| **Purpose** | Authenticates *who* the caller is and their role (`sub`, `role`, `jti`, `exp`). | Public, non-guessable identifier (`secrets.token_hex(3).upper()`) identifying a support case. |
| **Access Control** | Required on every protected API call via `Authorization: Bearer`. | **Never** acts as a credential or grants access by itself. |
| **Sensitive Data** | Contains zero student concerns, case summaries, or health details. | Tied to a DB record guarded by student ownership or explicit department/participant authorization. |

### Case Creation & Core Structures
- **Explicit Student Confirmation**: `POST /api/v1/chat/sessions/{session_id}/support-cases` requires `confirm_submission: true` (returns `422` otherwise). Students may accept the triaged department or pass `chosen_department_code` to select an alternative recommended department.
- **Atomic Transaction (`create_support_case`)**: Within a single DB transaction, the backend:
  1. Generates a unique `case_reference`.
  2. Creates **one** `SupportCase` (`status = AWAITING_REVIEW` if `requires_human_review`, else `TRIAGED`, plus urgency-based SLA `due_at`: 4h for `HIGH`, `SLA_OVERDUE_HOURS` for `MEDIUM`, ≥48h for `LOW`).
  3. Creates the primary `CaseDepartmentLink` (`is_primary = True`).
  4. Inserts the initial `CASE_CREATED` `CaseActivity` (`STUDENT_VISIBLE`).
  5. Sends `CASE_CREATED` or `HIGH_URGENCY_ALERT` notifications to primary department staff.
  6. Writes a `SUPPORT_CASE_CREATED` `AuditLog` entry.
- **No Duplicate Cases**: Participating departments are linked to the existing `SupportCase` via `CaseDepartmentLink` (`case_departments`) and `CaseParticipant` (`case_participants`), **never** by cloning a new `SupportCase`.
- **Assignments & Timeline**:
  - `CaseAssignment` (`case_assignments`) tracks per-department active/reassigned/completed staff task assignments (`assign_case_to_staff()`), transitioning `NEW`/`TRIAGED`/`AWAITING_REVIEW` cases to `ASSIGNED`.
  - `CaseActivity` (`case_activities`) records notes, assignments, sharing events, and status transitions (`previous_status` → `new_status`) with enforced `ActivityVisibility`:
    - `INTERNAL_DEPARTMENT`: Visible only to staff in `activity.department_id`, plus Coordinators/Admins.
    - `SHARED_DEPARTMENTS`: Visible to all participating departments, Coordinators, and Admins; **hidden from students**.
    - `STUDENT_VISIBLE`: Visible to participating staff, Coordinators, Admins, and the owning student.

### Centralized Multi-Department Case-Sharing Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    actor Student
    actor Coordinator
    actor MHStaff as Mental Health Staff
    actor ACStaff as Academic Support Staff
    participant API as FastAPI Backend
    participant DB as PostgreSQL (support_cases & case_* tables)

    Student->>API: POST /chat/sessions/{id}/support-cases (confirm_submission=true)
    API->>DB: Single TX: INSERT support_cases (CASE-PS1-8F29A1), case_departments (MENTAL_HEALTH, is_primary=true), case_activities, notifications
    API-->>Student: 201 Created (CASE-PS1-8F29A1)

    Coordinator->>API: POST /departments/me/cases/CASE-PS1-8F29A1/assign (staff_user_id=MHStaff)
    API->>DB: Single TX: INSERT case_assignments, case_participants, SET status=ASSIGNED, INSERT case_activities
    API-->>Coordinator: 200 OK

    Coordinator->>API: POST /departments/me/cases/CASE-PS1-8F29A1/participants (department_code=ACADEMIC_SUPPORT, staff_user_id=ACStaff)
    API->>DB: Single TX: INSERT case_departments (ACADEMIC_SUPPORT, is_primary=false), case_participants (ACStaff), SHARED_DEPARTMENTS activity, notifications
    API-->>Coordinator: 200 OK (Same centralized SupportCase)

    MHStaff->>API: POST .../updates (INTERNAL_DEPARTMENT private note)
    API->>DB: INSERT case_activities (visibility=INTERNAL_DEPARTMENT, dept=MENTAL_HEALTH)
    MHStaff->>API: POST .../updates (SHARED_DEPARTMENTS coordination note)
    API->>DB: INSERT case_activities (visibility=SHARED_DEPARTMENTS)

    ACStaff->>API: GET /departments/me/cases/CASE-PS1-8F29A1
    API->>DB: Authorize ACStaff via case_departments/case_participants & filter out MH INTERNAL_DEPARTMENT notes
    API-->>ACStaff: 200 OK (Centralized concern + SHARED_DEPARTMENTS & STUDENT_VISIBLE timeline)

    MHStaff->>API: PATCH .../status (status=RESOLVED, visibility=STUDENT_VISIBLE)
    API->>DB: UPDATE support_cases.status=RESOLVED, INSERT STATUS_CHANGE activity, notify Student
    Student->>API: GET /student/cases/CASE-PS1-8F29A1
    API-->>Student: 200 OK (Status RESOLVED + STUDENT_VISIBLE updates only)
```

---

## 10. Multi-Department Collaboration

### Concrete End-to-End Example (Mental Health + Academic Support)
1. **Primary Routing**: A student describes severe panic attacks alongside an upcoming exam deadline. Triage classifies `concern_category = MENTAL_HEALTH`, `urgency = HIGH`, `requires_human_review = True`, and surfaces both `MENTAL_HEALTH` (primary) and `ACADEMIC_SUPPORT` (secondary) recommendations.
2. **Single Centralized Case**: Upon confirmation, one `SupportCase` (`CASE-PS1-XXXXXX`, status `AWAITING_REVIEW`) is created with `MENTAL_HEALTH` as primary in `case_departments`.
3. **Authorized Multi-Department Sharing**: A coordinator assigns Mental Health staff and calls `POST .../participants` to add `ACADEMIC_SUPPORT` (and optionally an Academic Support advisor) to the **same** `SupportCase`.
4. **Shared Context Without Re-Explaining**: Both `GET /api/v1/departments/MENTAL_HEALTH/cases` and `GET /api/v1/departments/ACADEMIC_SUPPORT/cases` return the same case record (`original_concern`, `case_summary`, `conversation_context`).
5. **Cross-Department & Student Timeline**:
   - Mental Health posts an `INTERNAL_DEPARTMENT` counselling note (invisible to Academic Support and the student).
   - Mental Health and Academic Support post `SHARED_DEPARTMENTS` coordination notes visible to each other.
   - Status transitions (`ASSIGNED` → `IN_PROGRESS` → `RESOLVED`) with `STUDENT_VISIBLE` visibility update the student's progress view and trigger a `CASE_STATUS_UPDATED` notification.
6. **Strict Department Isolation**: Any unrelated department (such as `FINANCIAL_AID`) attempting to access `GET /api/v1/departments/me/cases/{case_reference}` or `GET /api/v1/departments/FINANCIAL_AID/cases` receives `403 PermissionDeniedError`.

---

## 11. Database Architecture

All 16 tables inherit `created_at` and `updated_at` (`TimestampMixin`) except `revoked_tokens` (which uses `revoked_at` and `expires_at`). All primary keys are `Uuid` (`uuid.uuid4`).

### Entity Summary

| Table | Model Class | Key Columns & Constraints | Primary Relationships |
|---|---|---|---|
| `users` | `User` | `id` (PK), `university_id` (UQ, IDX), `email` (UQ, IDX), `role` (IDX), `is_active`, `auth_provider` | 1:N `DepartmentMembership`, 1:N `ChatSession` |
| `revoked_tokens` | `RevokedToken` | `id` (PK), `jti` (UQ, IDX), `user_id` (FK→`users.id` CASCADE, IDX), `expires_at` | Tracks invalidated JWTs |
| `departments` | `Department` | `id` (PK), `code` (UQ, IDX), `name`, `is_active` (IDX), `eligibility_info`, `estimated_waiting_time` | 1:N `DepartmentMembership`, `DepartmentService`, `RoutingRule` |
| `department_memberships` | `DepartmentMembership` | `id` (PK), `department_id` (FK, IDX), `user_id` (FK, IDX), UQ(`department_id`, `user_id`) | Links staff/coordinators to departments |
| `department_services` | `DepartmentService` | `id` (PK), `department_id` (FK, IDX), `name`, UQ(`department_id`, `name`) | Services & service-level wait/eligibility |
| `routing_rules` | `RoutingRule` | `id` (PK), `concern_category` (IDX), `min_urgency`, `target_department_id` (FK, IDX), `priority`, `keywords` (JSON) | N:1 `Department` (`target_department`) |
| `chat_sessions` | `ChatSession` | `id` (PK), `student_id` (FK→`users.id` CASCADE, IDX), `status`, `latest_concern_summary` | 1:N `ChatMessage`, `TriageAssessment`, `SupportCase` |
| `chat_messages` | `ChatMessage` | `id` (PK), `session_id` (FK→`chat_sessions.id` CASCADE, IDX), `sender_type`, `content`, `metadata_json` (JSON) | N:1 `ChatSession` |
| `triage_assessments` | `TriageAssessment` | `id` (PK), `session_id` (FK, IDX), `student_id` (FK, IDX), `suggested_department_id` (FK SET NULL), `concern_category` (IDX), `urgency` (IDX), `recommendations_snapshot` (JSON) | N:1 `ChatSession`, `Department` |
| `support_cases` | `SupportCase` | `id` (PK), `case_reference` (UQ, IDX), `student_id` (FK RESTRICT, IDX), `chat_session_id` (FK SET NULL, IDX), `triage_assessment_id` (FK SET NULL), `primary_department_id` (FK RESTRICT, IDX), `recommended_department_id` (FK SET NULL), `assigned_staff_id` (FK SET NULL, IDX), `status` (IDX), `due_at` (IDX) | 1:N `CaseDepartmentLink`, `CaseParticipant`, `CaseAssignment`, `CaseActivity` |
| `case_departments` | `CaseDepartmentLink` | `id` (PK), `case_id` (FK CASCADE, IDX), `department_id` (FK CASCADE, IDX), `added_by_user_id` (FK SET NULL), `is_primary`, UQ(`case_id`, `department_id`) | Links authorized departments to a case |
| `case_participants` | `CaseParticipant` | `id` (PK), `case_id` (FK CASCADE, IDX), `user_id` (FK CASCADE, IDX), `department_id` (FK CASCADE, IDX), `added_by_user_id` (FK SET NULL), UQ(`case_id`, `user_id`) | Authorizes specific staff on a case |
| `case_assignments` | `CaseAssignment` | `id` (PK), `case_id` (FK CASCADE, IDX), `department_id` (FK CASCADE, IDX), `assigned_to_user_id` (FK RESTRICT, IDX), `assigned_by_user_id` (FK SET NULL), `status` | Tracks staff assignment history |
| `case_activities` | `CaseActivity` | `id` (PK), `case_id` (FK CASCADE, IDX), `department_id` (FK SET NULL, IDX), `staff_user_id` (FK SET NULL, IDX), `update_type`, `visibility` (IDX), `previous_status`, `new_status` | Chronological case timeline |
| `notifications` | `Notification` | `id` (PK), `recipient_user_id` (FK CASCADE, IDX), `case_id` (FK CASCADE, IDX), `notification_type`, `is_read` (IDX) | User/staff alerts |
| `audit_logs` | `AuditLog` | `id` (PK), `actor_user_id` (FK SET NULL, IDX), `action` (IDX), `resource_type`, `resource_id`, `details` (JSON) | Non-sensitive audit trail |

### PostgreSQL ER Diagram

```mermaid
erDiagram
    users ||--o{ revoked_tokens : "revokes"
    users ||--o{ department_memberships : "belongs_to"
    departments ||--o{ department_memberships : "has_staff"
    departments ||--o{ department_services : "offers"
    departments ||--o{ routing_rules : "target_of"

    users ||--o{ chat_sessions : "owns"
    chat_sessions ||--o{ chat_messages : "contains"
    chat_sessions ||--o{ triage_assessments : "assessed_by"
    users ||--o{ triage_assessments : "initiates"
    departments ||--o{ triage_assessments : "suggested_for"

    users ||--o{ support_cases : "submits_and_assigned"
    chat_sessions ||--o{ support_cases : "originates"
    triage_assessments ||--o{ support_cases : "informs"
    departments ||--o{ support_cases : "primary_or_recommended"

    support_cases ||--o{ case_departments : "linked_depts"
    departments ||--o{ case_departments : "participates_in"

    support_cases ||--o{ case_participants : "has_participants"
    users ||--o{ case_participants : "participates_in"
    departments ||--o{ case_participants : "dept_context"

    support_cases ||--o{ case_assignments : "assigned_via"
    users ||--o{ case_assignments : "assigned_to_or_by"
    departments ||--o{ case_assignments : "dept_scope"

    support_cases ||--o{ case_activities : "timeline"
    departments ||--o{ case_activities : "authored_by_dept"
    users ||--o{ case_activities : "authored_by_user"

    users ||--o{ notifications : "receives"
    support_cases ||--o{ notifications : "triggers"
    users ||--o{ audit_logs : "performs"
```

---

## 12. API Documentation

All endpoints below are prefixed with `/api/v1` (except `/health`, `/docs`, `/redoc`, `/openapi.json`).

### System & Health (`app/main.py`)
| Method | Path | Purpose | Role | Request / Response |
|---|---|---|---|---|
| `GET` | `/health` | Service & DB connectivity check | Public | Returns `{"status": "ok", "database": "ok"|"unavailable"}` |
| `GET` | `/docs` | Interactive Swagger UI | Public | HTML Swagger UI |

### Authentication (`app/api/v1/auth.py`)
| Method | Path | Purpose | Role | Key Request Fields | Expected Response |
|---|---|---|---|---|---|
| `POST` | `/api/v1/auth/login` | Authenticate student or staff | Public | `identifier` (email or university ID), `password` | `TokenResponse` (`access_token`, `expires_at`, `auth_mode`, `user`) |
| `GET` | `/api/v1/auth/me` | Current user profile & departments | Any authenticated | Bearer JWT | `UserRead` |
| `POST` | `/api/v1/auth/logout` | Revoke current JWT token | Any authenticated | Bearer JWT | `MessageResponse` |

### Chat Sessions (`app/api/v1/chat.py`)
| Method | Path | Purpose | Role | Key Request Fields | Expected Response |
|---|---|---|---|---|---|
| `POST` | `/api/v1/chat/sessions` | Create personal chat session | `STUDENT` | Optional `title` | `201` `ChatSessionRead` |
| `GET` | `/api/v1/chat/sessions` | List own chat sessions | `STUDENT` | — | `list[ChatSessionRead]` |
| `GET` | `/api/v1/chat/sessions/{session_id}` | Get session details & linked case refs | `STUDENT` (owner) | Path `session_id` | `ChatSessionDetail` |
| `POST` | `/api/v1/chat/sessions/{session_id}/messages` | Store student message & get LLM reply | `STUDENT` (owner) | `content` | `201` `ChatMessageExchangeResponse` |
| `GET` | `/api/v1/chat/sessions/{session_id}/messages` | List session message history | `STUDENT` (owner) | Path `session_id` | `list[ChatMessageRead]` |

### Triage & Recommendations (`app/api/v1/triage.py`)
| Method | Path | Purpose | Role | Key Request Fields | Expected Response |
|---|---|---|---|---|---|
| `POST` | `/api/v1/triage/analyze` | Run or re-run triage on session | `STUDENT` (owner) | `session_id`, optional `concern_text` | `TriageAssessmentRead` (includes `recommendations`) |
| `GET` | `/api/v1/triage/{assessment_id}` | Retrieve past assessment | `STUDENT` (owner) | Path `assessment_id` | `TriageAssessmentRead` |
| `GET` | `/api/v1/triage/{assessment_id}/recommendations` | Retrieve assessment recommendations | `STUDENT` (owner) | Path `assessment_id` | `list[RecommendationItem]` |

### Student Support Cases (`app/api/v1/student_cases.py`)
| Method | Path | Purpose | Role | Key Request Fields | Expected Response |
|---|---|---|---|---|---|
| `POST` | `/api/v1/chat/sessions/{session_id}/support-cases` | Create centralized Support Case | `STUDENT` (owner) | `confirm_submission` (must be `true`), optional `triage_assessment_id`, `chosen_department_code`, `additional_notes` | `201` `SupportCaseStudentDetail` |
| `GET` | `/api/v1/student/cases` | List own submitted cases | `STUDENT` | — | `list[SupportCaseStudentRead]` |
| `GET` | `/api/v1/student/cases/{case_reference}` | Track case & student-visible updates | `STUDENT` (owner) | Path `case_reference` | `SupportCaseStudentDetail` |

### Department Dashboards & Case Collaboration (`app/api/v1/department_cases.py`)
| Method | Path | Purpose | Role | Key Request Fields / Query | Expected Response |
|---|---|---|---|---|---|
| `GET` | `/api/v1/departments` | List active departments & services | Any authenticated | — | `list[DepartmentRead]` |
| `GET` | `/api/v1/departments/me/cases` | List authorized department/scope cases | `DEPARTMENT_STAFF`, `COORDINATOR`, `ADMIN` | Query: `status`, `urgency`, `department_code`, `overdue_only` | `list[SupportCaseStaffRead]` |
| `GET` | `/api/v1/departments/{department_code}/cases` | Department-filtered dashboard view | `DEPARTMENT_STAFF` (member of dept), `COORDINATOR`, `ADMIN` | Query: `status`, `urgency`, `overdue_only` | `list[SupportCaseStaffRead]` |
| `GET` | `/api/v1/departments/me/cases/{case_reference}` | View centralized case & permitted timeline | Authorized staff / `COORDINATOR` / `ADMIN` | Path `case_reference` | `SupportCaseStaffDetail` |
| `POST` | `/api/v1/departments/me/cases/{case_reference}/assign` | Assign case to staff member | Authorized staff / `COORDINATOR` / `ADMIN` | `staff_user_id`, optional `department_id`, `task_description` | `SupportCaseStaffDetail` |
| `POST` | `/api/v1/departments/me/cases/{case_reference}/updates` | Add note to centralized case | Authorized staff / `COORDINATOR` / `ADMIN` | `content`, `visibility` (`INTERNAL_DEPARTMENT`, `SHARED_DEPARTMENTS`, `STUDENT_VISIBLE`) | `CaseActivityRead` |
| `PATCH` | `/api/v1/departments/me/cases/{case_reference}/status` | Transition case status | Authorized staff / `COORDINATOR` / `ADMIN` (reopen `CLOSED` requires `COORDINATOR`/`ADMIN`) | `status`, optional `note`, `visibility` | `SupportCaseStaffDetail` |
| `POST` | `/api/v1/departments/me/cases/{case_reference}/participants` | Share case with another department/staff | Authorized staff / `COORDINATOR` / `ADMIN` | `reason`, optional `department_code`, `department_id`, `staff_user_id`, `role_in_case`, `can_view_full_concern` | `SupportCaseStaffDetail` |

### Notifications (`app/api/v1/notifications.py`)
| Method | Path | Purpose | Role | Query / Params | Expected Response |
|---|---|---|---|---|---|
| `GET` | `/api/v1/notifications` | List current user's notifications | Any authenticated | Query `unread_only` | `list[NotificationRead]` |
| `PATCH` | `/api/v1/notifications/{notification_id}/read` | Mark notification as read | Owner | Path `notification_id` | `NotificationRead` |

### Administration (`app/api/v1/admin.py`)
| Method | Path | Purpose | Role | Key Request Fields | Expected Response |
|---|---|---|---|---|---|
| `GET` | `/api/v1/admin/departments` | List all departments (incl. inactive) | `ADMIN` | — | `list[DepartmentRead]` |
| `POST` | `/api/v1/admin/departments` | Create department & optional services | `ADMIN` | `code`, `name`, `description`, `eligibility_info`, `estimated_waiting_time`, `services` | `201` `DepartmentRead` |
| `PATCH` | `/api/v1/admin/departments/{department_id}` | Update department metadata/status | `ADMIN` | Partial `DepartmentUpdate` | `DepartmentRead` |
| `POST` | `/api/v1/admin/departments/{department_id}/services` | Add service to department | `ADMIN` | `name`, `description`, optional wait/eligibility | `201` `DepartmentServiceRead` |
| `POST` | `/api/v1/admin/departments/{department_id}/memberships` | Add/update staff membership | `ADMIN` | `user_id`, `title`, `is_lead`, `is_active` | `201` `DepartmentMembershipRead` |
| `GET` | `/api/v1/admin/routing-rules` | List configured routing rules | `ADMIN` | — | `list[RoutingRuleRead]` |
| `POST` | `/api/v1/admin/routing-rules` | Create routing/escalation rule | `ADMIN` | `name`, `concern_category`, `min_urgency`, `target_department_code`, `priority`, `keywords`, etc. | `201` `RoutingRuleRead` |
| `GET` | `/api/v1/admin/users` | List all users | `ADMIN` | — | `list[UserRead]` |
| `POST` | `/api/v1/admin/users` | Create local user account | `ADMIN` | `university_id`, `email`, `full_name`, `password`, `role` | `201` `UserRead` |
| `PATCH` | `/api/v1/admin/users/{user_id}/activation` | Activate or deactivate user | `ADMIN` | `is_active` | `UserRead` |
| `GET` | `/api/v1/admin/reports/summary` | Aggregate case/SLA/multi-dept metrics | `ADMIN`, `COORDINATOR` | — | `AdminReportSummary` |

---

## 13. Security Architecture

- **Password Hashing**: Argon2id via `argon2-cffi` (`app/core/security.py`).
- **JWT Authentication**: HS256 signed tokens with 32+ character minimum `JWT_SECRET_KEY`, strict claim validation (`sub`, `role`, `exp`, `jti`), and explicit logout revocation in `revoked_tokens`.
- **Role-Based Access Control (RBAC)**: Enforced on every protected endpoint via `require_roles(...)`.
- **Department-Level Access**: `DEPARTMENT_STAFF` are strictly scoped to cases linked to their active `DepartmentMembership` or explicit `CaseParticipant` / `assigned_staff_id` records.
- **Student Ownership Validation**: `ChatSession`, `TriageAssessment`, `SupportCase` student endpoints, and `Notification` endpoints check `student_id == current_user.id` (or `recipient_user_id == current_user.id`).
- **Case Visibility Permissions**: `_filter_activities_for_user()` prevents `INTERNAL_DEPARTMENT` notes from leaking to other departments, and prevents both `INTERNAL_DEPARTMENT` and `SHARED_DEPARTMENTS` notes from leaking to students.
- **Sensitive Information Protection**: No student concerns, case details, or health information are stored in URLs, JWTs, or HTTP/audit logs (`RequestContextMiddleware` logs method/path/status/latency only; `audit_service.py` logs entity IDs and action types only).
- **Environment-Based Secrets**: All credentials (`DATABASE_URL`, `JWT_SECRET_KEY`, `LLM_API_KEY`) are loaded via `Settings` from `.env` / environment variables.
- **CORS Configuration**: Restricted via `CORS_ORIGINS` with explicit allowed methods and headers (`Authorization`, `Content-Type`, `X-Request-ID`).

---

## 14. Error Handling and Reliability

- **API Error Handling**: `register_exception_handlers()` in `app/middleware/error_handler.py` converts `AppError` subclasses (`401`, `403`, `404`, `409`, `422`) to structured `{"detail": ..., "code": ...}` payloads and catches unhandled exceptions as generic `500 INTERNAL_SERVER_ERROR` without exposing stack traces to clients.
- **Database Transactions**: Multi-record operations (`create_support_case`, `assign_case_to_staff`, `update_case_status`, `add_case_participant_or_department`) execute atomically with `try ... db.commit() ... except: db.rollback(); raise`.
- **External LLM Failures & Timeouts**: `HTTPExternalLLMProvider` uses configurable `LLM_TIMEOUT_SECONDS` (`20.0s` default) and raises `LLMProviderUnavailableError` on network, HTTP, or Pydantic schema validation failures.
- **Safe Fallback Responses**: `build_safe_fallback_result()` ensures chat and triage endpoints never crash on LLM downtime and automatically flag the request for coordinator human review (`requires_human_review = True`, `is_fallback = True`).
- **Input Validation**: All request bodies, query enums, status transitions (`_ALLOWED_STATUS_TRANSITIONS`), and LLM responses are validated via Pydantic v2 and service-layer guards.
- **Logging**: Structured stdout logging with per-request `X-Request-ID` correlation headers (`RequestContextMiddleware`).

---

## 15. Configuration and Deployment

### Environment Configuration (`.env`)
Copy `backend/.env.example` to `backend/.env`:

```env
APP_NAME=Student Triage & Routing API
APP_ENV=development
DEBUG=true
API_V1_PREFIX=/api/v1

DATABASE_URL=postgresql+psycopg://<user>:<password>@<neon-host>/<dbname>?sslmode=require
JWT_SECRET_KEY=<replace-with-at-least-32-random-characters>
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60
AUTH_MODE=local

CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
LLM_PROVIDER=mock
CASE_REFERENCE_PREFIX=CASE-PS1
SLA_OVERDUE_HOURS=24
```

### Migrations, Seeding & Local Execution

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

alembic upgrade head
python scripts/seed_all.py

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Swagger UI is available at `http://localhost:8000/docs` and health status at `http://localhost:8000/health`.

### Docker & Docker Compose
- **`backend/Dockerfile`**: Builds on `python:3.12-slim`, installs `requirements.txt`, runs `alembic upgrade head` on startup, and launches `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
- **`backend/docker-compose.yml`**: Runs a `postgres:16-alpine` service (`db`) with healthcheck alongside the `api` container (`LLM_PROVIDER=mock` by default for local compose):

```powershell
cd backend
docker compose up --build
docker compose exec api python scripts/seed_all.py
```

---

## 16. Testing Architecture

### Pytest Setup & Test Database (`tests/conftest.py`)
- Uses an isolated in-memory **SQLite** database (`sqlite:///:memory:` with `StaticPool` and `PRAGMA foreign_keys=ON`), overriding FastAPI's `get_db` dependency per test.
- Each test starts with a clean schema (`Base.metadata.create_all`) seeded via `seed_departments_and_rules()` and `seed_demo_users()`.

### Implemented Test Suites
- **`tests/test_auth.py`**: Login via university ID and email, minimal JWT claim verification, invalid credential rejection, `/auth/me`, `/auth/logout` token revocation, and RBAC `403`/`401` checks.
- **`tests/test_chat_triage.py`**: Chat session lifecycle, cross-student isolation (`403`), `MockLLMProvider` replies, DB-backed recommendations, concern update within the same session, and `LLMProviderUnavailableError` safe fallback.
- **`tests/test_cases_and_sharing.py`**: Explicit submission confirmation (`422` when false), unique `CASE-PS1-XXXXXX` references, student case ownership isolation, unrelated-department `403` isolation, multi-department sharing on one case ID, and `INTERNAL_DEPARTMENT` vs `SHARED_DEPARTMENTS` vs `STUDENT_VISIBLE` visibility filtering.
- **`tests/test_api_docs_and_filters.py`**: `/docs` & `/openapi.json` verification, 5-department catalog check, and department-specific dashboard filtering (`urgency=HIGH` + cross-department `403`).
- **`tests/test_admin_and_e2e.py`**: Dynamic department creation + routing rule evaluation (`CAREER_SERVICES`), user activation/deactivation, and a full end-to-end multi-department workflow (student chat → triage → single case creation → coordinator assignment & sharing → multi-department updates/status transitions → invalid transition `422` → student tracking → admin summary report).

### Observed Verification Status
- **Isolated Automated Tests (`pytest`)**: `14 passed` (with 1 Starlette `httpx` deprecation warning) against the isolated in-memory SQLite test harness (`tests/conftest.py`), ensuring automated tests never modify Neon application data.
- **Live Neon PostgreSQL Integration (`scripts/verify_neon_integration.py`)**: Verified against the configured Neon Serverless PostgreSQL pooled endpoint (`postgresql+psycopg`, `pool_pre_ping=True`, `pool_recycle=300`, `connect_timeout=10`):
  - `alembic upgrade head` (`70cef82f6a4a_initial_schema`) applied cleanly (`PostgresqlImpl`) and verified all 17 tables (`alembic_version` + 16 application tables).
  - `scripts/seed_all.py` executed idempotently (`5 departments, 9 demo users` on repeated runs without duplicates).
  - Verified `/health` (`{"status": "ok", "database": "ok"}`), transaction rollback isolation, user creation/retrieval, JWT login, chat persistence, triage persistence, support case creation, multi-department collaboration, and cleanup of synthetic test data.

---

## 17. Future Integration (Planned / Not Yet Implemented)

The following items remain deferred beyond Backend Phase 1 (note that the basic testing frontend in `frontend/` and live Neon PostgreSQL integration have now been completed):
1. **Production React + TypeScript + Vite Frontend**: Polishing UI/UX, accessibility, and production features on top of the Phase 1 testing frontend (`frontend/`).
2. **University Single Sign-On (SSO)**: SAML/OIDC integration (`auth_provider="sso"`), replacing or supplementing the hackathon local credential flow.
3. **Live External LLM Provider Verification**: Configuring and testing `LLM_PROVIDER=http` against a production external LLM API key and endpoint.
4. **Production Email / Push Notification Delivery**: Currently `notifications` are persisted in PostgreSQL for API polling; external SMTP/email or webhook dispatch is not yet integrated.
5. **Cloud Deployment & CI/CD**: Hosting, TLS termination, secret manager integration, and automated pipelines.
6. **Additional University Departments**: Onboarding new campus support units dynamically through `/api/v1/admin/departments` and `/api/v1/admin/routing-rules`.
