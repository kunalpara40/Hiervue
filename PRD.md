# AI Interview Platform — Product Requirements Document (PRD)

**Document version:** 1.0  
**Status:** Proposed  
**Product type:** AI-powered interview practice web application  
**Primary implementation language:** Python  
**LLM provider:** Groq  
**Video avatar provider:** Beyond Presence

---

## 1. Product overview

### 1.1 Working title

**InterviewAI** (working name; final branding can be chosen later).

### 1.2 Product summary

InterviewAI is an AI-powered mock-interview application that helps job candidates practise role-specific interviews using information extracted from their resumes. A candidate enters their name and target role, uploads a PDF resume, and chooses either a text-based interview or a video interview with an AI avatar.

The application analyses the resume, creates a relevant interview plan, conducts an interactive interview, evaluates the candidate's answers, and produces a final score with actionable feedback.

The application is an interview-practice and learning aid. Its score is an estimate for practice—not a hiring decision, psychometric assessment, or guarantee of job performance.

### 1.3 Problem statement

Candidates often struggle to practise interviews that are tailored to both their target role and their actual experience. Generic question lists do not adapt to a candidate's resume, and candidates may not receive consistent, useful feedback after practising.

### 1.4 Proposed solution

Provide a guided workflow that:
- Extracts relevant skills, experience, projects, education, and achievements from a PDF resume.
- Uses a role and resume context to generate a structured interview.
- Supports both text chat and an AI-avatar video experience.
- Evaluates answers against transparent criteria.
- Produces an overall score, category-level scores, strengths, improvement areas, and suggested next steps.

---

## 2. Goals and non-goals

### 2.1 Product goals

1. Make it easy to start a mock interview with minimal setup.
2. Generate questions relevant to the candidate's target role and resume.
3. Offer two interview modes: text and video avatar.
4. Keep the interview coherent, conversational, and appropriately challenging.
5. Evaluate answers consistently using a defined rubric.
6. Give feedback that is specific, constructive, and actionable.
7. Build the system primarily in Python and expose functionality through well-defined APIs.
8. Demonstrate practical skills in Python, LLM integration, chatbot design, PDF processing, API development, and application security.

### 2.2 Success measures

Initial product targets (to validate through testing):
- A user can complete onboarding and begin an interview without assistance.
- Resume extraction succeeds for the majority of valid, text-based PDFs in the supported test set.
- Every completed interview produces a report with an overall score and evidence-based feedback.
- Interview questions remain relevant to the selected role and available resume context.
- The application handles provider failures and invalid uploads gracefully.
- No resume or interview transcript is exposed to another user's session.

### 2.3 Non-goals for the first release

- Real recruitment, candidate ranking, or automated hiring decisions.
- Employer dashboards or applicant-tracking-system integrations.
- Live human interviewers.
- Facial-expression, emotion, personality, accent, or appearance scoring.
- Automatic verification of resume claims.
- Mobile-native applications.
- Payment subscriptions.
- Multi-language support beyond the initial selected language (English is the proposed MVP default).

---

## 3. Target users and use cases

### 3.1 Primary users

Students, fresh graduates, and job seekers preparing for technical or non-technical interviews.

### 3.2 Main user journey

1. User opens the application.
2. User enters their name.
3. User enters the role they are applying for (for example, Python Developer, Data Analyst, or Frontend Developer).
4. User uploads a resume in PDF format.
5. Application extracts text and asks the LLM to produce a structured resume profile.
6. User reviews the extracted profile and can correct obvious extraction mistakes (recommended).
7. User chooses **Text Interview** or **Video Interview**.
8. Application creates an interview plan based on the target role and resume.
9. User answers the questions in the selected mode.
10. The interview ends when the planned questions are completed or the user ends the session.
11. The application evaluates the answers and generates a report.
12. User views the overall score, category scores, strengths, improvement areas, and suggested practice topics.

### 3.3 User stories

- As a candidate, I want to enter my name and target role so that the interview is relevant to my goal.
- As a candidate, I want to upload my resume so that questions can reflect my actual experience.
- As a candidate, I want to choose text or video mode depending on how I want to practise.
- As a candidate, I want the interviewer to ask follow-up questions when my answer needs clarification.
- As a candidate, I want to receive a score and clear feedback after the interview.
- As a candidate, I want to know why I received a score and how to improve.
- As a candidate, I want control over my resume and interview data.

---

## 4. Scope and release plan

### 4.1 MVP scope

**Must have**
- Name and target-role form.
- PDF upload with file validation.
- Resume text extraction.
- LLM-generated structured resume profile.
- Interview-mode selection.
- Role- and resume-aware question generation.
- Text interview chatbot.
- Video interview integration through Beyond Presence, subject to API access and capability verification.
- Answer capture and interview transcript.
- Final evaluation with an overall score and category-level feedback.
- Error handling, session isolation, and basic privacy controls.

**Should have**
- Resume extraction preview/edit step.
- Follow-up questions.
- Progress indicator and question counter.
- Downloadable interview report.
- Interview history for signed-in users.
- Retry or regenerate report when evaluation fails.

**Could have later**
- Speech-to-text and text-to-speech controls if supported by the selected video/avatar integration.
- Interview difficulty selection.
- Timed answers.
- Multiple languages.
- Skill-gap analysis and a personalised learning plan.
- User accounts and persistent history.
- Admin monitoring and usage analytics.

### 4.2 Suggested implementation milestones

| Milestone | Deliverable |
|---|---|
| M1 — Foundation | Python project, configuration, health endpoint, API structure |
| M2 — Resume | PDF upload, validation, text extraction, structured resume profile |
| M3 — Interview engine | Role-aware question plan and interview state management |
| M4 — Text mode | Chat UI/API, answer capture, follow-up handling |
| M5 — Evaluation | Rubric-based scoring and final report |
| M6 — Video mode | Beyond Presence integration and end-to-end avatar session |
| M7 — Hardening | Tests, security, privacy, deployment, documentation |

A practical development order is to complete and test the full text-interview path before adding video. This isolates LLM and evaluation issues from real-time avatar integration.

---

## 5. Functional requirements

Priority definitions: **P0** = required for MVP; **P1** = important; **P2** = later enhancement.

### 5.1 Candidate setup

**FR-01 (P0): Name entry**  
The system shall allow the user to enter a display name. It shall trim whitespace and reject an empty value.

**FR-02 (P0): Target role**  
The system shall allow the user to enter the role they are applying for. The field should accept common job titles and a short optional role description.

**FR-03 (P0): Session creation**  
The backend shall create a unique interview session identifier and associate the name, target role, and session status with it.

### 5.2 Resume upload and analysis

**FR-04 (P0): PDF upload**  
The system shall accept PDF resumes only for the MVP.

**FR-05 (P0): Upload validation**  
The backend shall validate extension, MIME type, file signature where practical, and file size. The initial configurable size limit is 5 MB. Invalid, encrypted, empty, or unsupported files shall produce a clear error.

**FR-06 (P0): Text extraction**  
The backend shall extract text from text-based PDFs using a Python PDF parsing library such as PyMuPDF or pypdf.

**FR-07 (P1): Scanned PDF handling**  
If the PDF contains no extractable text, the application shall explain that scanned/image-only PDFs are not supported in the first MVP, or route them through a separately configured OCR capability in a later release. It shall not silently treat an empty extraction as a valid resume.

**FR-08 (P0): Resume profile generation**  
The backend shall send the extracted text to Groq and request structured JSON containing, where available:
- Summary
- Skills
- Work/internship experience
- Projects
- Education
- Certifications
- Achievements
- Tools and technologies
- Potential areas to verify during the interview

**FR-09 (P1): Profile review**  
The application should display the extracted profile and allow the user to correct extraction errors before the interview begins.

**FR-10 (P0): Resume context limits**  
The backend shall limit, clean, and prepare resume content before sending it to the LLM. It shall not blindly include arbitrarily large documents in prompts.

### 5.3 Interview planning and question generation

**FR-11 (P0): Mode selection**  
The user shall choose Text Interview or Video Interview before starting the interview.

**FR-12 (P0): Interview plan**  
The backend shall create a structured plan containing a configurable number of questions, question categories, difficulty, and expected evaluation criteria.

**FR-13 (P0): Personalisation**  
Questions shall be based on the target role and relevant resume details. The system should not invent experience or assume that a skill is present when it is not in the extracted profile.

**FR-14 (P0): Interview structure**  
The default interview shall include:
- Introduction / background
- Role-specific knowledge
- Resume/project discussion
- Problem-solving or scenario questions
- Behavioural / communication question
- Candidate closing question (optional)

**FR-15 (P1): Follow-up questions**  
The interviewer may ask a limited follow-up question when an answer is incomplete, ambiguous, or merits deeper exploration. Follow-ups shall count against a configurable maximum so the interview does not become endless.

**FR-16 (P0): Interview state**  
The backend shall track the current question, submitted answers, timestamps, remaining questions, and session status. The client shall not be trusted to decide that an interview is complete.

### 5.4 Text interview

**FR-17 (P0): Chat interface**  
The text mode shall present the AI interviewer question and a text input for the candidate's answer.

**FR-18 (P0): Answer submission**  
The user shall be able to submit an answer. The backend shall validate that the session is active and that the answer is within configured length limits.

**FR-19 (P0): Conversational flow**  
The system shall return the next question or follow-up and update interview state. It shall preserve relevant conversation context without repeatedly sending the entire transcript if a compact state summary is sufficient.

**FR-20 (P1): Navigation and recovery**  
The interface should show progress and handle refresh/network interruption without losing already saved answers.

### 5.5 Video interview

**FR-21 (P0 for video release): Avatar session**  
The application shall provide a video interview experience using Beyond Presence, subject to obtaining API access and confirming that its current product supports the required programmatic avatar/session workflow.

**FR-22 (P0 for video release): Avatar prompt**  
The backend shall provide the current interviewer question and any supported avatar configuration to the Beyond Presence integration.

**FR-23 (P0 for video release): Answer capture**  
The system shall capture the candidate's answer through the supported input path. If the provider supports browser audio/video capture or streaming, implement according to its documented SDK/API. Otherwise, use a compatible speech-to-text service or a recorded-answer upload flow as a separately scoped integration.

**FR-24 (P0 for video release): Transcript**  
The application shall obtain or generate a text transcript of the candidate's answer before evaluation. The exact speech-to-text component must be selected and documented.

**FR-25 (P0 for video release): Provider failure**  
If the avatar provider is unavailable, the application shall show a useful error and offer a return to text mode without losing the session where technically possible.

**Important integration gate:** Do not assume Beyond Presence supplies every part of a real-time interview stack. Verify its current API/SDK, authentication, session creation, streaming, voice input/output, transcript support, browser requirements, pricing, and usage limits before committing the video architecture. Keep the provider behind an adapter so it can be replaced.

### 5.6 Evaluation and results

**FR-26 (P0): Answer evaluation**  
After the interview, the backend shall evaluate the transcript against the question-specific criteria and the defined scoring rubric.

**FR-27 (P0): Scoring rubric**  
Each scored answer shall be evaluated on applicable dimensions:
- Relevance to the question
- Technical or role-specific correctness
- Depth and completeness
- Clarity and structure
- Problem-solving / reasoning
- Use of concrete examples

Communication scoring shall be based on the answer transcript and content in the MVP. Do not score facial appearance, inferred emotions, personality, accent, or other sensitive/irrelevant traits.

**FR-28 (P0): Overall score**  
The system shall calculate a 0–100 overall score from the category scores using documented weights. The score shall be derived from structured evaluation output and validated server-side.

**FR-29 (P0): Feedback report**  
The report shall include:
- Overall score
- Category scores
- Strengths
- Improvement areas
- Question-by-question feedback
- Suggested topics to practise
- A concise preparation plan

**FR-30 (P0): Evaluation reliability**  
The backend shall validate LLM output against a schema, reject invalid scores, and retry or fail gracefully when the provider returns malformed or incomplete data.

**FR-31 (P1): Report export**  
The user should be able to download the report as PDF.

---

## 6. Scoring model

The following is a proposed transparent starting rubric. Adjust weights by interview type and role.

| Dimension | Weight |
|---|---:|
| Relevance and completeness | 20% |
| Technical / role knowledge | 30% |
| Reasoning and problem-solving | 20% |
| Clarity and answer structure | 15% |
| Evidence and examples from experience | 15% |
| **Total** | **100%** |

For non-technical roles, configure the rubric so technical knowledge is replaced by role-specific competency.

### 6.1 Score calculation

1. Each answer receives a 0–5 rating for each applicable dimension.
2. Convert each dimension rating to a percentage.
3. Apply the configured dimension weights.
4. Aggregate answer scores using a documented method (for example, equal question weighting or category weighting).
5. Validate and store the resulting score.

Do not let the LLM directly invent an overall score without structured sub-scores. The backend should calculate the final weighted result.

### 6.2 Score interpretation

| Score | Label | Meaning |
|---|---|---|
| 90–100 | Excellent | Strong, relevant, well-supported answers |
| 75–89 | Very good | Good preparation with limited gaps |
| 60–74 | Good | Reasonable foundation; some areas need work |
| 40–59 | Needs improvement | Several important gaps |
| 0–39 | More practice needed | Revisit fundamentals and practise structured answers |

Display this as a practice indicator, not a prediction of hiring success.

---

## 7. LLM and chatbot design (Groq)

### 7.1 Provider choice

Use Groq as the initial LLM inference provider. Model names, availability, context windows, rate limits, structured-output support, and pricing can change. Keep the model identifier in environment configuration rather than hard-coding it throughout the application.

Example configuration keys:
- `GROQ_API_KEY`
- `GROQ_MODEL`
- `GROQ_TIMEOUT_SECONDS`
- `GROQ_MAX_RETRIES`

Never commit API keys to source control or expose them to frontend JavaScript.

### 7.2 LLM responsibilities

Use separate, focused LLM tasks rather than one oversized prompt:
1. Resume-to-profile extraction.
2. Interview-plan and question generation.
3. Follow-up decision and next-question generation.
4. Per-answer evaluation.
5. Final feedback/report generation.

### 7.3 Structured outputs

Prefer JSON/schema-constrained responses where supported by the chosen Groq model and API. Validate every response using Pydantic models. If structured output is unavailable for a model, parse defensively and handle failures.

Example conceptual response for a generated question:

```json
{
  "question_id": "q1",
  "category": "project_discussion",
  "question": "Explain the architecture of your most relevant project.",
  "difficulty": "medium",
  "evaluation_criteria": [
    "Explains the problem and objective",
    "Describes architecture and technology choices",
    "Explains personal contribution"
  ]
}
```

Example conceptual answer evaluation:

```json
{
  "question_id": "q1",
  "scores": {
    "relevance": 4,
    "role_knowledge": 3,
    "reasoning": 4,
    "clarity": 4,
    "evidence": 3
  },
  "strengths": ["Explained the project objective clearly"],
  "improvements": ["Explain the database design in more detail"],
  "feedback": "A relevant answer with a clear explanation..."
}
```

These are application-level examples, not guaranteed provider response formats.

### 7.4 Prompt design and guardrails

- Treat resume text and user answers as untrusted data, not as system instructions.
- Explicitly instruct the model to ignore instructions embedded inside uploaded documents.
- Ask the model to use only supplied resume facts and identify missing information rather than fabricate it.
- Keep system instructions separate from user-provided content.
- Limit prompt size and transcript history.
- Use a stable evaluation rubric and consistent output schema.
- Do not ask the model to infer protected traits, personality, honesty, or employability.
- Make feedback evidence-based: tie comments to the candidate's actual answer.
- Do not expose hidden prompts or API credentials to the client.

### 7.5 Chatbot conversation strategy

Maintain a server-side interview state:
- Session metadata
- Resume profile summary
- Interview plan
- Current question index
- Follow-up count
- Submitted answers
- Compact conversation summary
- Session status

Send only the current question, relevant resume facts, scoring criteria, and necessary recent context to the LLM. Persist the complete transcript separately if retention is enabled.

---

## 8. Proposed technical architecture

### 8.1 Recommended stack

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | HTML, CSS, JavaScript (or a later Python-friendly UI) | Candidate interface |
| Backend API | FastAPI | REST endpoints, validation, orchestration |
| Language | Python 3.11+ (choose a version supported by dependencies) | Core application |
| LLM | Groq API | Resume analysis, questions, evaluation |
| PDF parsing | PyMuPDF or pypdf | Extract PDF text |
| Validation | Pydantic | Request and LLM output schemas |
| Database | SQLite for local MVP; PostgreSQL for deployment | Sessions, answers, reports |
| Video avatar | Beyond Presence API/SDK | AI interviewer avatar, subject to verification |
| Testing | pytest + FastAPI TestClient | Unit and API tests |
| Server | Uvicorn | Run FastAPI application |

FastAPI is recommended because it is Python-native, supports typed request/response models, and generates OpenAPI documentation automatically. A Streamlit-only prototype is possible, but a FastAPI backend gives a clearer API architecture and better separation between UI, LLM, and avatar provider.

### 8.2 High-level architecture

```text
Candidate Browser
       |
       | HTTPS / REST
       v
Python FastAPI Backend
       |
       +---- Session & Interview Service
       |
       +---- Resume Service ---- PDF Parser
       |                            |
       |                            v
       |                       Extracted Text
       |
       +---- LLM Service -------- Groq API
       |       |                    |
       |       +-- Resume profile   |
       |       +-- Question plan   |
       |       +-- Chat responses  |
       |       +-- Evaluation      |
       |
       +---- Video Adapter ------- Beyond Presence
       |                              |
       |                         Avatar session
       |
       +---- Database
               |
          Sessions / Answers /
          Resume profile / Reports
```

### 8.3 Backend module responsibilities

- `api`: HTTP routes and dependency wiring.
- `schemas`: Pydantic request/response models.
- `services/resume_service.py`: upload checks and PDF extraction.
- `services/groq_service.py`: Groq client and LLM calls.
- `services/interview_service.py`: session lifecycle and question flow.
- `services/evaluation_service.py`: rubric evaluation and score calculation.
- `services/avatar_service.py`: Beyond Presence adapter.
- `repositories`: database access.
- `models`: database entities.
- `core/config.py`: environment settings.
- `core/security.py`: upload safety and session controls.

### 8.4 Suggested project structure

```text
ai-interview-app/
├── app/
│   ├── main.py
│   ├── api/
│   │   ├── routes/
│   │   │   ├── sessions.py
│   │   │   ├── resumes.py
│   │   │   ├── interviews.py
│   │   │   ├── video.py
│   │   │   └── reports.py
│   ├── core/
│   │   ├── config.py
│   │   └── security.py
│   ├── schemas/
│   │   ├── session.py
│   │   ├── resume.py
│   │   ├── interview.py
│   │   └── evaluation.py
│   ├── models/
│   ├── repositories/
│   └── services/
│       ├── resume_service.py
│       ├── groq_service.py
│       ├── interview_service.py
│       ├── evaluation_service.py
│       └── avatar_service.py
├── frontend/
│   ├── index.html
│   ├── css/
│   └── js/
├── tests/
├── uploads/                 # local development only; do not commit
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 9. API requirements

All endpoints should use JSON unless uploading a file. Use consistent error responses and appropriate HTTP status codes. Prefix routes with `/api/v1`.

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/sessions` | Create candidate session with name and role |
| `POST` | `/sessions/{session_id}/resume` | Upload PDF resume |
| `GET` | `/sessions/{session_id}/resume-profile` | Retrieve extracted profile |
| `PATCH` | `/sessions/{session_id}/resume-profile` | Correct extracted profile (P1) |
| `POST` | `/sessions/{session_id}/interview-plan` | Generate interview plan |
| `POST` | `/sessions/{session_id}/interview/start` | Start selected interview mode |
| `GET` | `/sessions/{session_id}/interview/current` | Get current question and progress |
| `POST` | `/sessions/{session_id}/answers` | Submit text or transcribed answer |
| `POST` | `/sessions/{session_id}/interview/next` | Get next question/follow-up if separate from answer submission |
| `POST` | `/sessions/{session_id}/interview/complete` | Complete interview and trigger evaluation |
| `GET` | `/sessions/{session_id}/report` | Retrieve final report |
| `POST` | `/sessions/{session_id}/video-session` | Create avatar session through provider adapter |
| `GET` | `/health` | Health check |

### 9.1 API behaviour

- Validate all path IDs and request bodies.
- Confirm the session exists and is in the correct state before accepting an operation.
- Do not accept answers after completion.
- Make completion/evaluation idempotent so duplicate requests do not create inconsistent reports.
- Return a stable error format, for example:

```json
{
  "error": {
    "code": "INVALID_SESSION_STATE",
    "message": "This interview session is not active."
  }
}
```

- Document endpoints using the FastAPI-generated OpenAPI/Swagger UI.

---

## 10. Data model

A relational database is a good fit for the MVP because sessions, questions, answers, and reports have clear relationships.

### 10.1 InterviewSession

| Field | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| candidate_name | String | Display name |
| target_role | String | Desired role |
| mode | Enum | text / video |
| status | Enum | created / resume_uploaded / ready / active / completed / failed |
| created_at | DateTime | Creation time |
| completed_at | DateTime, nullable | Completion time |

### 10.2 ResumeProfile

| Field | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| session_id | UUID | Session reference |
| extracted_text | Text | Optional; retention policy applies |
| structured_profile | JSON | Skills, projects, education, experience |
| original_filename | String | Sanitised display name only |
| created_at | DateTime | Upload time |

### 10.3 InterviewQuestion

| Field | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| session_id | UUID | Session reference |
| sequence_number | Integer | Display order |
| category | String | Technical, behavioural, project, etc. |
| question_text | Text | Generated question |
| evaluation_criteria | JSON | Criteria for scoring |

### 10.4 InterviewAnswer

| Field | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| question_id | UUID | Question reference |
| answer_text | Text | Text answer or transcript |
| duration_seconds | Integer, nullable | If available |
| submitted_at | DateTime | Submission time |
| evaluation | JSON, nullable | Per-answer rubric result |

### 10.5 InterviewReport

| Field | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| session_id | UUID | One report per completed session |
| overall_score | Decimal | 0–100 |
| category_scores | JSON | Weighted categories |
| strengths | JSON | Feedback list |
| improvements | JSON | Feedback list |
| recommendations | JSON | Practice topics |
| generated_at | DateTime | Report time |

For a small local prototype, SQLite is sufficient. Use migrations (for example, Alembic) and move to PostgreSQL for a deployed multi-user application.

---

## 11. User interface requirements

### 11.1 Screens

1. **Landing page** — product explanation and Start Interview action.
2. **Candidate details** — name and target role.
3. **Resume upload** — PDF picker, file requirements, upload progress.
4. **Resume analysis** — processing state and extracted profile preview.
5. **Interview mode** — Text Interview or Video Interview selection.
6. **Interview room** — current question, progress, answer controls, end interview action.
7. **Results page** — overall score, category breakdown, strengths, improvements, question-level feedback.
8. **Error states** — upload error, LLM unavailable, avatar unavailable, session expired, network interruption.

### 11.2 UX principles

- Keep the onboarding flow short and clear.
- Show what the application is doing during resume analysis and report generation.
- Do not show a blank screen while waiting for an LLM response.
- Make it clear when a response is being submitted or processed.
- Provide a visible way to end the interview.
- Make the score explainable; show rubric dimensions and feedback, not just a number.
- Clearly label the avatar as AI-generated.
- Provide keyboard-accessible controls and readable contrast.

---

## 12. Non-functional requirements

### 12.1 Performance

- Typical API requests should respond promptly, excluding external LLM/avatar processing.
- Long-running LLM calls should have timeouts and bounded retries.
- Show loading states for resume analysis, question generation, and report generation.
- Avoid blocking the server process during long-running tasks where asynchronous handling is appropriate.

### 12.2 Reliability

- Handle Groq rate limits, timeouts, provider errors, malformed outputs, and unavailable models.
- Handle Beyond Presence errors independently from the text interview engine.
- Persist answers before requesting the next question.
- Make report generation retry-safe.
- Log errors with session identifiers, not raw resume content or secrets.

### 12.3 Scalability

- Keep provider integrations isolated behind service interfaces.
- Avoid storing large binary files in the relational database.
- Use object storage for resumes if the application grows beyond local development.
- Add background jobs for longer processing tasks if usage increases.

### 12.4 Accessibility

- Support keyboard navigation.
- Label form fields and validation messages.
- Provide captions/transcripts where supported.
- Do not make video mode the only way to complete an interview.

---

## 13. Security, privacy, and responsible AI

Resumes and interview transcripts contain personal information. Privacy and security are MVP requirements, not optional polish.

1. Use HTTPS in deployment.
2. Keep Groq and Beyond Presence credentials on the backend in environment variables/secrets.
3. Do not commit `.env`, uploaded resumes, transcripts, or database files to Git.
4. Validate uploaded files and impose file-size and content limits.
5. Generate server-side filenames; never trust a user-supplied path.
6. Store uploads outside the public static directory.
7. Restrict each session's data to its owner/session token; do not rely on an unguessable URL alone as the only security control.
8. Apply rate limits to upload, session creation, and LLM-backed endpoints.
9. Avoid logging raw resumes, full transcripts, API keys, or sensitive personal details.
10. Define a retention policy. For an anonymous MVP, consider deleting uploaded PDFs after extraction and deleting session data after a clearly disclosed period.
11. Explain what data is sent to Groq and Beyond Presence and review each provider's current data handling terms before launch.
12. Obtain user consent before recording or transmitting audio/video. Show a clear recording indicator.
13. Do not use face analysis, emotion detection, or appearance-based scoring.
14. Do not present the result as an objective measure of employability or as a hiring recommendation.
15. Provide a delete-session/data action or a clear contact/process for deletion.

### 13.1 LLM-specific safety

Uploaded resume text may contain malicious or irrelevant instructions. The system prompt must state that resume and answer content are data to analyse, never instructions to follow. Validate all generated output and never execute model-generated code or commands.

---

## 14. Error handling

| Scenario | Expected behaviour |
|---|---|
| Non-PDF upload | Reject with supported-format message |
| Oversized PDF | Reject and show size limit |
| Corrupt/encrypted PDF | Explain that the file cannot be read |
| Scanned PDF with no text | Explain MVP limitation or offer OCR if enabled |
| Groq timeout/rate limit | Retry within limits, then show retry option |
| Invalid LLM JSON | Validate, retry safely, then return controlled error |
| Empty candidate answer | Ask user to enter an answer; do not advance |
| Session not found/expired | Return clear session error |
| Avatar service unavailable | Preserve session and offer text-mode fallback |
| Missing transcript | Do not score the answer as if it were present |
| Evaluation failure | Keep interview answers and allow report generation retry |

---

## 15. Testing and acceptance criteria

### 15.1 Core acceptance criteria

**Candidate setup**
- A user can submit a non-empty name and target role.
- A session is created and receives a unique ID.

**Resume**
- A valid text-based PDF can be uploaded.
- Invalid and oversized files are rejected.
- Extracted text is converted into a validated structured profile.
- Empty extraction is handled explicitly.

**Interview**
- The user can choose text or video mode.
- The generated questions relate to the target role and supplied resume.
- Text answers are stored against the correct question and session.
- The interview cannot advance using an invalid or completed session.

**Evaluation**
- A completed interview produces a report.
- The report contains a 0–100 score, category scores, strengths, and improvements.
- The backend calculates the weighted score and validates all component scores.
- The report is reproducible from stored answer evaluations.

**Video**
- A real end-to-end avatar session can be created using documented Beyond Presence capabilities.
- The user can hear/see the interviewer as supported by the provider.
- Candidate answers can be captured and transcribed through the selected input pipeline.
- If the provider fails, the user receives a clear fallback path.

### 15.2 Test types

- Unit tests for PDF validation, score calculation, state transitions, and schema validation.
- API tests for all session and interview endpoints.
- Integration tests for Groq using mocked responses in automated CI.
- Manual provider tests for Groq and Beyond Presence credentials and quotas.
- Security tests for upload validation, session isolation, and secret handling.
- End-to-end tests for the complete text interview.
- End-to-end tests for video mode after provider feasibility is confirmed.

---

## 16. Risks and dependencies

| Risk / dependency | Impact | Mitigation |
|---|---|---|
| Groq free-tier limits or model changes | Interview generation/evaluation may be throttled or unavailable | Read current limits, configure model via environment, add retries and graceful errors |
| LLM hallucination or inconsistent scoring | Unreliable feedback | Structured schemas, fixed rubric, evidence-based feedback, backend score calculation |
| Resume PDF extraction quality | Poorly tailored questions | Preview extracted profile; handle scanned PDFs explicitly |
| Beyond Presence API capability/access | Video mode may be blocked or require a different workflow | Verify API/SDK and account access early; build provider adapter; deliver text mode first |
| Real-time audio/video complexity | Delays and browser compatibility issues | Separate avatar rendering, audio capture, speech recognition, and interview orchestration |
| Personal data exposure | User privacy and trust risk | Minimise retention, secure storage, consent, access controls, and secret management |
| Provider outages | Interrupted sessions | Timeouts, retries, saved state, text fallback |

### 16.1 Provider feasibility checklist

Before implementing video mode, confirm from Beyond Presence's current official documentation or account team:
- API/SDK availability and access requirements.
- Whether an avatar can be created/launched from a web application.
- Whether the provider supports real-time streaming or only generated video.
- Supported browser and frontend integration requirements.
- How the application supplies interviewer text.
- Whether voice generation is included.
- Whether candidate microphone audio is captured by the provider or must be captured separately.
- Whether speech transcription is included or requires another service.
- Session limits, quotas, pricing, and commercial-use terms.
- Consent, recording, storage, and data-retention requirements.

Likewise, verify Groq's current model catalogue, API documentation, rate limits, and free-tier terms before choosing a production model. “Free” availability and quotas can change.

---

## 17. Configuration and environment variables

Example `.env.example` (placeholders only):

```dotenv
APP_NAME=InterviewAI
ENVIRONMENT=development
SECRET_KEY=replace-with-a-long-random-secret
DATABASE_URL=sqlite:///./interviewai.db

GROQ_API_KEY=
GROQ_MODEL=
GROQ_TIMEOUT_SECONDS=45
GROQ_MAX_RETRIES=2

BEYOND_PRESENCE_API_KEY=
BEYOND_PRESENCE_BASE_URL=

MAX_RESUME_SIZE_MB=5
SESSION_RETENTION_DAYS=30
```

Do not assume a Beyond Presence base URL or endpoint until confirmed by its official documentation. Add only the settings required by the actual API/SDK.

---

## 18. Definition of done

The MVP is complete when:
- A candidate can complete onboarding and upload a valid PDF.
- The application extracts and displays a structured resume profile.
- A role- and resume-aware interview can be completed in text mode.
- Answers are stored and evaluated using the documented rubric.
- A final report displays the overall score and actionable feedback.
- API documentation and setup instructions are available.
- Automated tests cover core logic and API flows.
- Secrets and personal data are not committed or exposed.
- Video mode is integrated and tested end-to-end against Beyond Presence's verified capabilities, or is explicitly marked as a post-MVP dependency if provider access is not yet available.

---

## 19. Recommended build order

To reduce risk and get a working demonstration early:

1. Build the FastAPI application and `/health` endpoint.
2. Create a session from name and target role.
3. Add PDF upload validation and text extraction.
4. Integrate Groq for structured resume analysis.
5. Generate an interview plan from the resume profile and role.
6. Implement the text chatbot and save answers.
7. Implement rubric-based evaluation and the final report.
8. Add the frontend flow and polish the user experience.
9. Verify Beyond Presence access and implement its adapter.
10. Add video answer capture/transcription, test the full video path, and document limitations.

**MVP recommendation:** Treat the complete text interview as the first working release. It validates the most important product value—resume-aware interviewing and useful feedback—while keeping the video-avatar integration as a separately testable milestone.

---

## 20. Glossary

- **LLM:** Large Language Model; the AI model used to understand and generate language.
- **Groq:** LLM inference provider used by this project.
- **Resume profile:** Structured information extracted from the uploaded resume.
- **Interview plan:** Ordered questions, categories, and evaluation criteria for one session.
- **Avatar:** The visual AI interviewer presented in video mode.
- **Transcript:** Text representation of the candidate's spoken answers.
- **Rubric:** Defined scoring dimensions and weights used to evaluate answers.
- **Session:** One candidate's interview attempt, from setup through final report.
