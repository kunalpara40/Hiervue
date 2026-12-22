# InterviewAI

AI-powered mock-interview practice platform built with **FastAPI**, **Groq LLM**, **SQLAlchemy/Alembic**, and a **Beyond Presence** video avatar adapter.

> **Practice Aid Disclaimer:** Scores are transparent practice estimates calculated on the backend from structured rubric ratings. They are not hiring decisions, psychometric assessments, or predictions of job performance.

---

## Features

- **Candidate onboarding & session isolation** — Unique session ID + HMAC-SHA256 hashed opaque session token (`X-Session-Token`).
- **Secure PDF resume upload** — Validates `.pdf` extension, MIME type, `%PDF-` signature, size limit (5 MB default), empty/encrypted/corrupt/scanned PDFs, server-generated filenames outside static directories, and deletes uploaded files immediately after extraction by default.
- **Structured resume profile extraction & editing** — Focused Groq prompt extracts skills, experience, projects, education, certifications, achievements, tools, and areas to verify. Candidates can review and edit extracted data before starting.
- **Tailored interview planning** — Generates a balanced structure (introduction, role knowledge, project discussion, problem-solving, behavioural, optional closing) grounded strictly in supplied resume facts.
- **Interactive text interview** — Saves answers *before* requesting optional follow-up decisions, tracks progress/follow-up caps, preserves state across browser refresh.
- **Beyond Presence avatar adapter** — Isolated behind an abstract `AvatarProvider` interface with explicit consent gating and automatic fallback to Text Mode when unconfigured or unavailable.
- **Transparent rubric evaluation** — Backend calculates weighted 0–100 score from validated 0–5 sub-scores:
  - Relevance and completeness: **20%**
  - Technical / role knowledge: **30%**
  - Reasoning and problem-solving: **20%**
  - Clarity and answer structure: **15%**
  - Evidence and examples from experience: **15%**
- **Actionable report & PDF export** — Overall score, label, dimension/category breakdowns, strengths, improvements, question-by-question feedback, practice topics, preparation plan, retry/regenerate endpoint, and downloadable PDF (`reportlab`).
- **Privacy & responsible AI** — Prompt-injection delimiters on all untrusted data, no logging of raw resumes/transcripts/secrets, rate limiting, security headers, and one-click session deletion (`DELETE /api/v1/sessions/{id}`).

---

## Project Structure

```text
├── app/
│   ├── main.py
│   ├── api/
│   │   ├── dependencies.py
│   │   └── routes/
│   │       ├── sessions.py
│   │       ├── resumes.py
│   │       ├── interviews.py
│   │       ├── video.py
│   │       └── reports.py
│   ├── core/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── exceptions.py
│   │   ├── rate_limit.py
│   │   └── security.py
│   ├── schemas/
│   │   ├── session.py
│   │   ├── resume.py
│   │   ├── interview.py
│   │   ├── evaluation.py
│   │   └── video.py
│   ├── models/
│   │   └── entities.py
│   ├── repositories/
│   │   └── interview_repository.py
│   └── services/
│       ├── resume_service.py
│       ├── groq_service.py
│       ├── interview_service.py
│       ├── evaluation_service.py
│       ├── avatar_service.py
│       └── pdf_export_service.py
├── alembic/
├── alembic.ini
├── frontend/
│   ├── index.html
│   ├── css/styles.css
│   └── js/
│       ├── api.js
│       └── app.js
├── tests/
├── uploads/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Setup & Running Locally

1. **Create and activate a virtual environment** (Python 3.11+):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. **Configure environment variables**:
   ```powershell
   Copy-Item .env.example .env
   ```
   Fill in `SECRET_KEY`, `GROQ_API_KEY`, and `GROQ_MODEL`.
   > Do not assume a Beyond Presence base URL until confirmed by official Beyond Presence documentation. Leave `BEYOND_PRESENCE_API_KEY` and `BEYOND_PRESENCE_BASE_URL` blank to use Text Interview mode.

3. **Run database migrations** (optional — SQLite tables are also auto-created on startup for local dev):
   ```powershell
   alembic upgrade head
   ```

4. **Start the FastAPI backend**:
   ```powershell
   uvicorn app.main:app --reload
   ```
   - Built-in HTML/JS UI: `http://127.0.0.1:8000`
   - OpenAPI / Swagger UI: `http://127.0.0.1:8000/docs`
   - Health check: `http://127.0.0.1:8000/health`

5. **Run the Streamlit UI (optional Python-native UI, in a second terminal)**:
   ```powershell
   streamlit run streamlit_app.py
   ```
   - Streamlit UI: `http://localhost:8501` (connects to the FastAPI backend at `http://127.0.0.1:8000`)

---

## Testing

Run the automated test suite (uses an isolated SQLite DB and mocked Groq/Beyond Presence responses):

```powershell
pytest -v
```

---

## API Overview (`/api/v1`)

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/sessions` | Create candidate session (returns `session_token`) |
| `GET` | `/api/v1/sessions/{session_id}` | Get session metadata & status |
| `DELETE` | `/api/v1/sessions/{session_id}` | Delete session and all associated data |
| `POST` | `/api/v1/sessions/{session_id}/resume` | Upload PDF resume & extract profile |
| `GET` | `/api/v1/sessions/{session_id}/resume-profile` | Retrieve extracted profile |
| `PATCH` | `/api/v1/sessions/{session_id}/resume-profile` | Edit/correct extracted profile |
| `POST` | `/api/v1/sessions/{session_id}/interview-plan` | Generate tailored interview plan |
| `GET` | `/api/v1/sessions/{session_id}/interview-plan` | Retrieve interview plan |
| `POST` | `/api/v1/sessions/{session_id}/interview/start` | Start text or video mode |
| `GET` | `/api/v1/sessions/{session_id}/interview/current` | Get current question, progress & transcript |
| `POST` | `/api/v1/sessions/{session_id}/answers` | Submit answer and advance / follow up |
| `POST` | `/api/v1/sessions/{session_id}/interview/next` | Fetch next pending question |
| `POST` | `/api/v1/sessions/{session_id}/interview/complete` | Complete interview & evaluate (idempotent) |
| `GET` | `/api/v1/sessions/{session_id}/report` | Retrieve final evaluation report |
| `POST` | `/api/v1/sessions/{session_id}/report/retry` | Retry/regenerate evaluation report |
| `GET` | `/api/v1/sessions/{session_id}/report/pdf` | Download report as PDF |
| `GET` | `/api/v1/sessions/{session_id}/video-session/status` | Check Beyond Presence adapter status |
| `POST` | `/api/v1/sessions/{session_id}/video-session` | Create AI avatar session (consent required) |

All session-scoped routes require the `X-Session-Token: <token>` header (or `Authorization: Bearer <token>`).

Errors follow a consistent schema:
```json
{
  "error": {
    "code": "INVALID_SESSION_STATE",
    "message": "This interview session is not active."
  }
}
```
