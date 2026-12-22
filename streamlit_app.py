"""Streamlit UI client for InterviewAI (talks to the FastAPI backend over /api/v1)."""

from __future__ import annotations

from typing import Any

import httpx
import streamlit as st
import streamlit.components.v1 as components

from auth import AuthUser, create_demo_user
from auth_pages import render_login_page, render_signup_page
from dashboard_ui import (
    render_candidate_bubble,
    render_dashboard_topbar,
    render_onboarding_intro,
    render_priya_bubble,
    show_priya_typing,
)
from landing_page import render_landing_page

DEFAULT_API_BASE = "http://127.0.0.1:8000"
STEPS = ["landing", "details", "upload", "profile", "mode", "interview", "results"]
STEP_LABELS = {
    "landing": "Welcome",
    "details": "1. Details",
    "upload": "2. Resume",
    "profile": "3. Review",
    "mode": "4. Mode",
    "interview": "5. Interview",
    "results": "6. Results",
}


class ApiClientError(Exception):
    """Structured error returned from the FastAPI backend."""

    def __init__(self, code: str, message: str, status_code: int = 0) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def _api_base() -> str:
    return st.session_state.get("api_base", DEFAULT_API_BASE).rstrip("/")


def api_request(
    path: str,
    *,
    method: str = "GET",
    json_body: dict[str, Any] | None = None,
    files: dict[str, Any] | None = None,
    timeout: float = 60.0,
) -> Any:
    """Send a request to the FastAPI backend with session token authentication."""
    url = f"{_api_base()}/api/v1{path}"
    headers: dict[str, str] = {}
    token = st.session_state.get("session_token")
    if token:
        headers["X-Session-Token"] = token

    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.request(
                method=method,
                url=url,
                headers=headers,
                json=json_body,
                files=files,
            )
    except httpx.RequestError as exc:
        raise ApiClientError(
            "NETWORK_ERROR",
            f"Could not reach the backend server at {_api_base()}. "
            "Make sure `uvicorn app.main:app --reload` is running.",
        ) from exc

    if response.status_code >= 400:
        code = f"HTTP_{response.status_code}"
        message = "Request failed. Please try again."
        try:
            data = response.json()
            if isinstance(data, dict) and isinstance(data.get("error"), dict):
                code = data["error"].get("code", code)
                message = data["error"].get("message", message)
        except ValueError:
            pass
        raise ApiClientError(code, message, response.status_code)

    if response.status_code == 204:
        return None
    if response.headers.get("content-type", "").startswith("application/pdf"):
        return response.content
    return response.json()


def fetch_health() -> dict[str, Any] | None:
    try:
        with httpx.Client(timeout=4.0) as client:
            r = client.get(f"{_api_base()}/health")
        if r.status_code == 200:
            return r.json()
    except httpx.RequestError:
        return None
    return None


def init_state() -> None:
    defaults: dict[str, Any] = {
        "api_base": DEFAULT_API_BASE,
        "screen": "landing",
        "auth_user": None,
        "onboarding_name": "",
        "session_id": None,
        "session_token": None,
        "candidate_name": "",
        "target_role": "",
        "profile_data": None,
        "interview_state": None,
        "video_stream_url": None,
        "video_message": "",
        "report_data": None,
        "pdf_bytes": None,
        "last_interviewer_msg": "",
        "show_priya_typing": False,
        "flash_info": None,
        "flash_error": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def reset_session_state() -> None:
    for key in (
        "onboarding_name",
        "session_id",
        "session_token",
        "candidate_name",
        "target_role",
        "profile_data",
        "interview_state",
        "video_stream_url",
        "video_message",
        "report_data",
        "pdf_bytes",
        "last_interviewer_msg",
    ):
        st.session_state[key] = None if key not in ("candidate_name", "target_role", "video_message", "last_interviewer_msg") else ""
    st.session_state["screen"] = "landing"


def format_cat(name: str) -> str:
    return str(name or "general").replace("_", " ").title()


def render_sidebar() -> None:
    with st.sidebar:
        st.title("InterviewAI")
        st.caption("AI Mock Interview Practice Platform")

        api_url = st.text_input("Backend API URL", value=st.session_state["api_base"])
        if api_url.strip():
            st.session_state["api_base"] = api_url.strip()

        health = fetch_health()
        if health:
            st.success("Backend: Online")
            col1, col2 = st.columns(2)
            col1.caption(f"Groq: {'✅' if health.get('groq_configured') else '❌'}")
            col2.caption(f"Video: {'✅' if health.get('beyond_presence_configured') else '⚠️ Fallback'}")
        else:
            st.error("Backend: Offline — start `uvicorn app.main:app --reload`")

        st.divider()
        current_screen = st.session_state["screen"]
        current_idx = STEPS.index(current_screen) if current_screen in STEPS else 0
        st.subheader("Progress")
        for idx, step in enumerate(STEPS):
            if step == "landing":
                continue
            prefix = "✅" if idx < current_idx else ("👉" if idx == current_idx else "○")
            st.write(f"{prefix} {STEP_LABELS[step]}")

        if st.session_state["session_id"]:
            st.divider()
            st.caption(f"**Candidate:** {st.session_state['candidate_name']}")
            st.caption(f"**Role:** {st.session_state['target_role']}")
            if st.button("Delete session data", type="secondary", use_container_width=True):
                try:
                    api_request(
                        f"/sessions/{st.session_state['session_id']}",
                        method="DELETE",
                    )
                except ApiClientError:
                    pass
                reset_session_state()
                st.session_state["flash_info"] = "Your session and associated data have been deleted."
                st.rerun()

        if st.session_state.get("auth_user"):
            user: AuthUser = st.session_state["auth_user"]
            st.divider()
            if user.is_demo:
                st.info("Demo Mode (No account required)")
            else:
                st.caption(f"**Signed in as:** {user.full_name}")
                st.caption(user.email)
            if st.button("Log Out", use_container_width=True):
                st.session_state["auth_user"] = None
                reset_session_state()
                st.rerun()

        st.divider()
        st.caption(
            "Practice Aid Disclaimer: Scores are practice estimates only — not hiring "
            "decisions or psychometric assessments."
        )


def render_alerts() -> None:
    if st.session_state.get("flash_error"):
        st.error(st.session_state["flash_error"])
        st.session_state["flash_error"] = None
    if st.session_state.get("flash_info"):
        st.info(st.session_state["flash_info"])
        st.session_state["flash_info"] = None


def screen_landing() -> None:
    def _go_to_dashboard() -> None:
        if st.session_state.get("auth_user"):
            st.session_state["screen"] = "details"
        else:
            st.session_state["screen"] = "login"
        st.rerun()

    render_landing_page(on_start=_go_to_dashboard)


def _complete_auth(user: AuthUser) -> None:
    st.session_state["auth_user"] = user
    st.session_state["screen"] = "details"
    st.rerun()


def screen_details() -> None:
    render_onboarding_intro()

    onboarding_name = st.session_state.get("onboarding_name", "").strip()

    # Step 1: Priya asks for candidate's name
    render_priya_bubble("Hi! What's your name?")

    if not onboarding_name:
        if st.session_state.pop("show_priya_typing", False):
            show_priya_typing(1.1)

        with st.form("onboarding_name_form", clear_on_submit=True):
            c_in, c_btn = st.columns([6.5, 1.0], vertical_alignment="center")
            name_val = c_in.text_input(
                "Your name",
                max_chars=120,
                placeholder="Type your name, for example Priya Sharma",
                label_visibility="collapsed",
            )
            send_name = c_btn.form_submit_button("↑", type="primary", use_container_width=True)

        if send_name:
            if not name_val.strip():
                st.error("Please enter your name to continue.")
                return
            st.session_state["onboarding_name"] = name_val.strip()
            st.session_state["show_priya_typing"] = True
            st.rerun()
        return

    # Step 2: Candidate's name bubble + Priya asks for target role
    render_candidate_bubble(onboarding_name)

    if st.session_state.pop("show_priya_typing", False):
        show_priya_typing(1.2)

    render_priya_bubble(
        f"Nice to meet you, {onboarding_name}! Which role are you applying for?",
        helper_hint="For example: AI Engineer, Software Developer",
    )

    with st.form("details_form", clear_on_submit=True):
        c_in, c_btn = st.columns([6.5, 1.0], vertical_alignment="center")
        role = c_in.text_input(
            "Target role",
            max_chars=160,
            placeholder="Type the role, for example AI Engineer",
            label_visibility="collapsed",
        )
        submitted = c_btn.form_submit_button("↑", type="primary", use_container_width=True)

    with st.expander("Optional: add job description or change name"):
        role_desc = st.text_area(
            "Optional role description / job focus",
            max_chars=1200,
            placeholder="Paste key responsibilities or focus areas (optional)...",
            key="onboarding_role_desc",
        )
        if st.button("Edit my name", type="secondary"):
            st.session_state["onboarding_name"] = ""
            st.rerun()

    if submitted:
        if not role.strip():
            st.error("Please enter your target role.")
            return
        try:
            created = api_request(
                "/sessions",
                method="POST",
                json_body={
                    "candidate_name": onboarding_name,
                    "target_role": role.strip(),
                    "role_description": (role_desc or "").strip() or None,
                },
            )
            st.session_state["session_id"] = created["id"]
            st.session_state["session_token"] = created["session_token"]
            st.session_state["candidate_name"] = created["candidate_name"]
            st.session_state["target_role"] = created["target_role"]
            st.session_state["screen"] = "upload"
            st.rerun()
        except ApiClientError as exc:
            st.error(exc.message)


def screen_upload() -> None:
    st.header("Upload Your Resume (PDF)")
    st.write(
        "Requirements: Text-based **.pdf** file only, max **5 MB**. "
        "Scanned/image-only or password-protected PDFs are not supported in the MVP."
    )

    uploaded = st.file_uploader("Choose a PDF resume", type=["pdf"])

    col_back, col_go = st.columns([1, 3])
    if col_back.button("Back"):
        st.session_state["screen"] = "details"
        st.rerun()

    if col_go.button("Analyse Resume", type="primary", disabled=uploaded is None):
        if uploaded is None:
            return
        with st.spinner("Extracting text and analysing resume with Groq AI..."):
            try:
                profile = api_request(
                    f"/sessions/{st.session_state['session_id']}/resume",
                    method="POST",
                    files={
                        "file": (
                            uploaded.name,
                            uploaded.getvalue(),
                            uploaded.type or "application/pdf",
                        )
                    },
                    timeout=90.0,
                )
                st.session_state["profile_data"] = profile
                st.session_state["screen"] = "profile"
                st.rerun()
            except ApiClientError as exc:
                st.error(exc.message)


def screen_profile() -> None:
    st.header("Review Extracted Resume Profile")
    profile_resp = st.session_state.get("profile_data") or {}
    p = profile_resp.get("structured_profile") or {}
    st.caption(f"Source file: `{profile_resp.get('original_filename', 'resume.pdf')}`")

    with st.form("profile_edit_form"):
        summary = st.text_area("Summary", value=p.get("summary", ""), height=90)
        c1, c2 = st.columns(2)
        skills_str = c1.text_area(
            "Skills (comma-separated)",
            value=", ".join(p.get("skills") or []),
            height=90,
        )
        tools_str = c2.text_area(
            "Tools & technologies (comma-separated)",
            value=", ".join(p.get("tools_and_technologies") or []),
            height=90,
        )
        c3, c4 = st.columns(2)
        certs_str = c3.text_area(
            "Certifications (one per line)",
            value="\n".join(p.get("certifications") or []),
            height=80,
        )
        ach_str = c4.text_area(
            "Achievements (one per line)",
            value="\n".join(p.get("achievements") or []),
            height=80,
        )

        col_upload, col_save, col_next = st.columns([1.2, 1.2, 2])
        reupload = col_upload.form_submit_button("Upload Different PDF")
        save_edits = col_save.form_submit_button("Save Edits")
        continue_btn = col_next.form_submit_button("Looks Good — Choose Mode", type="primary")

    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Experience")
        for exp in p.get("experience") or []:
            st.write(f"- **{exp.get('role', '')}** — {exp.get('company', '')} ({exp.get('duration', '')})")
        if not p.get("experience"):
            st.caption("None listed")

        st.subheader("Education")
        for edu in p.get("education") or []:
            st.write(f"- {edu.get('degree', '')} — {edu.get('institution', '')} ({edu.get('year', '')})")
        if not p.get("education"):
            st.caption("None listed")

    with col_b:
        st.subheader("Projects")
        for proj in p.get("projects") or []:
            st.write(f"- **{proj.get('name', '')}**: {proj.get('description', '')}")
        if not p.get("projects"):
            st.caption("None listed")

        st.subheader("Areas to verify in interview")
        for area in p.get("areas_to_verify") or []:
            st.write(f"- {area}")
        if not p.get("areas_to_verify"):
            st.caption("None flagged")

    if reupload:
        st.session_state["screen"] = "upload"
        st.rerun()

    if save_edits or continue_btn:
        patch = {
            "summary": summary.strip(),
            "skills": [s.strip() for s in skills_str.split(",") if s.strip()],
            "tools_and_technologies": [s.strip() for s in tools_str.split(",") if s.strip()],
            "certifications": [s.strip() for s in certs_str.splitlines() if s.strip()],
            "achievements": [s.strip() for s in ach_str.splitlines() if s.strip()],
        }
        try:
            updated = api_request(
                f"/sessions/{st.session_state['session_id']}/resume-profile",
                method="PATCH",
                json_body=patch,
            )
            st.session_state["profile_data"] = updated
            if save_edits:
                st.success("Profile edits saved.")
            if continue_btn:
                st.session_state["screen"] = "mode"
                st.rerun()
        except ApiClientError as exc:
            st.error(exc.message)


def screen_mode() -> None:
    st.header("Choose Interview Mode & Settings")
    sid = st.session_state["session_id"]

    video_status = None
    try:
        video_status = api_request(f"/sessions/{sid}/video-session/status")
    except ApiClientError:
        pass

    mode_choice = st.radio(
        "Interview mode",
        options=["text", "video"],
        format_func=lambda m: (
            "Text Interview (Recommended MVP)"
            if m == "text"
            else "Video Interview (AI-generated avatar via Beyond Presence)"
        ),
    )

    if video_status and not video_status.get("available") and mode_choice == "video":
        st.warning(video_status.get("message", "Video provider is not configured; will fall back to Text Mode."))

    video_consent = False
    if mode_choice == "video":
        video_consent = st.checkbox(
            "I understand this avatar is AI-generated and consent to transmitting audio/video "
            "and transcript data to the configured avatar provider."
        )

    c1, c2 = st.columns(2)
    num_questions = c1.selectbox("Number of questions", options=[4, 6, 8], index=1)
    difficulty = c2.selectbox("Target difficulty", options=["easy", "medium", "hard"], index=1)

    col_back, col_start = st.columns([1, 3])
    if col_back.button("Back"):
        st.session_state["screen"] = "profile"
        st.rerun()

    if col_start.button("Start Interview", type="primary"):
        if mode_choice == "video" and not video_consent:
            st.error("Please confirm the audio/video consent checkbox to use Video Mode.")
            return

        with st.spinner("Generating tailored interview plan from your resume..."):
            try:
                api_request(
                    f"/sessions/{sid}/interview-plan",
                    method="POST",
                    json_body={
                        "num_questions": num_questions,
                        "difficulty": difficulty,
                        "max_followups": 3,
                    },
                    timeout=90.0,
                )

                active_mode = mode_choice
                if mode_choice == "video":
                    try:
                        vs = api_request(
                            f"/sessions/{sid}/video-session",
                            method="POST",
                            json_body={"consent_confirmed": True},
                            timeout=45.0,
                        )
                        st.session_state["video_stream_url"] = vs.get("stream_url")
                        st.session_state["video_message"] = vs.get("message", "")
                    except ApiClientError as video_err:
                        active_mode = "text"
                        video_consent = False
                        st.session_state["video_stream_url"] = None
                        st.session_state["flash_info"] = (
                            f"Video avatar unavailable — switched to Text Mode: {video_err.message}"
                        )

                api_request(
                    f"/sessions/{sid}/interview/start",
                    method="POST",
                    json_body={"mode": active_mode, "video_consent": video_consent},
                )
                current = api_request(f"/sessions/{sid}/interview/current")
                st.session_state["interview_state"] = current
                st.session_state["screen"] = "interview"
                st.rerun()
            except ApiClientError as exc:
                st.error(exc.message)


def screen_interview() -> None:
    sid = st.session_state["session_id"]
    current = st.session_state.get("interview_state")
    if not current:
        try:
            current = api_request(f"/sessions/{sid}/interview/current")
            st.session_state["interview_state"] = current
        except ApiClientError as exc:
            st.error(exc.message)
            return

    progress = current.get("progress") or {}
    total = progress.get("total_questions") or 1
    answered = progress.get("answered_count") or 0
    pct = progress.get("percent_complete") or 0
    mode = current.get("mode", "text")

    top_l, top_r1, top_r2 = st.columns([3, 1.3, 1.3])
    top_l.header("Interview Room")
    top_l.caption(
        f"Mode: **{mode.title()}** · Question {min(answered + 1, total)} of {total} · "
        f"Follow-ups: {progress.get('followups_used', 0)}/{progress.get('max_followups', 3)}"
    )

    if mode == "video":
        if top_r1.button("Switch to Text Mode", use_container_width=True):
            try:
                api_request(
                    f"/sessions/{sid}/interview/start",
                    method="POST",
                    json_body={"mode": "text", "video_consent": False},
                )
                st.session_state["video_stream_url"] = None
                st.session_state["interview_state"] = api_request(f"/sessions/{sid}/interview/current")
                st.session_state["flash_info"] = "Switched to Text Mode. Your saved answers are preserved."
                st.rerun()
            except ApiClientError as exc:
                st.error(exc.message)

    if top_r2.button("End & Evaluate", type="secondary", use_container_width=True):
        _complete_and_go_results(sid)
        return

    st.progress(pct / 100.0)

    # Beyond Presence avatar panel when in video mode
    if mode == "video":
        st.info("**Priya · AI-generated interviewer avatar (Beyond Presence)** — Allow camera/mic access to speak.")
        stream_url = st.session_state.get("video_stream_url")
        if stream_url:
            components.iframe(stream_url, height=480, scrolling=False)
            st.markdown(f"[Open avatar in a new tab]({stream_url})")

    # Conversation transcript (Priya & Candidate)
    candidate_label = st.session_state.get("candidate_name") or "You"
    for item in current.get("transcript") or []:
        render_priya_bubble(
            item.get("question_text", ""),
            meta=format_cat(item.get("category", "")),
        )
        if item.get("answer_text"):
            render_candidate_bubble(item["answer_text"], candidate_name=candidate_label)

    # Brief realistic typing pause before Priya replies
    if st.session_state.pop("show_priya_typing", False):
        show_priya_typing(1.4)

    if st.session_state.get("last_interviewer_msg"):
        render_priya_bubble(st.session_state["last_interviewer_msg"])
        st.session_state["last_interviewer_msg"] = ""

    question = current.get("current_question")
    if not question:
        st.success("You have answered all planned questions!")
        if st.button("Generate Evaluation Report", type="primary"):
            _complete_and_go_results(sid)
        return

    tag = " · Follow-up" if question.get("is_followup") else ""
    q_meta = f"{format_cat(question.get('category', ''))} · {question.get('difficulty', 'medium')}{tag}"
    render_priya_bubble(question.get("question_text", ""), meta=q_meta, active=True)

    with st.form(f"answer_form_{question['id']}", clear_on_submit=True):
        answer_text = st.text_area(
            "Your answer",
            max_chars=5000,
            height=150,
            placeholder="Type a clear, structured answer. Concrete examples from your projects help!",
        )
        submit_ans = st.form_submit_button("Submit Answer", type="primary")

    if submit_ans:
        if not answer_text.strip():
            st.error("Please enter an answer before submitting.")
            return
        with st.spinner("Sending your answer to Priya..."):
            try:
                resp = api_request(
                    f"/sessions/{sid}/answers",
                    method="POST",
                    json_body={
                        "question_id": question["id"],
                        "answer_text": answer_text.strip(),
                    },
                    timeout=60.0,
                )
                st.session_state["last_interviewer_msg"] = resp.get("interviewer_message", "")
                st.session_state["show_priya_typing"] = True
                st.session_state["interview_state"] = api_request(f"/sessions/{sid}/interview/current")
                st.rerun()
            except ApiClientError as exc:
                st.error(exc.message)


def _complete_and_go_results(sid: str) -> None:
    with st.spinner("Evaluating your answers against the scoring rubric..."):
        try:
            report = api_request(
                f"/sessions/{sid}/interview/complete",
                method="POST",
                timeout=120.0,
            )
            st.session_state["report_data"] = report
            st.session_state["pdf_bytes"] = None
            st.session_state["screen"] = "results"
            st.rerun()
        except ApiClientError as exc:
            st.error(f"Evaluation failed: {exc.message}")


def screen_results() -> None:
    sid = st.session_state["session_id"]
    report = st.session_state.get("report_data")
    if not report:
        try:
            report = api_request(f"/sessions/{sid}/report")
            st.session_state["report_data"] = report
        except ApiClientError as exc:
            st.error(exc.message)
            return

    st.header("Your Interview Evaluation Report")
    st.caption(report.get("disclaimer", ""))

    m1, m2, m3 = st.columns(3)
    m1.metric("Overall Practice Score", f"{report['overall_score']:.1f} / 100")
    m2.metric("Band", report.get("score_label", "--"))
    m3.metric("Questions Evaluated", len(report.get("question_feedback") or []))

    # Action bar
    a1, a2, a3 = st.columns(3)
    if a1.button("Prepare PDF Download", use_container_width=True):
        try:
            st.session_state["pdf_bytes"] = api_request(f"/sessions/{sid}/report/pdf")
        except ApiClientError as exc:
            st.error(exc.message)
    if st.session_state.get("pdf_bytes"):
        a1.download_button(
            "Download PDF Report",
            data=st.session_state["pdf_bytes"],
            file_name=f"interviewai-report-{sid[:8]}.pdf",
            mime="application/pdf",
            type="primary",
            use_container_width=True,
        )

    if a2.button("Regenerate Report", use_container_width=True):
        with st.spinner("Regenerating evaluation..."):
            try:
                st.session_state["report_data"] = api_request(
                    f"/sessions/{sid}/report/retry",
                    method="POST",
                    timeout=120.0,
                )
                st.session_state["pdf_bytes"] = None
                st.rerun()
            except ApiClientError as exc:
                st.error(exc.message)

    if a3.button("Start New Interview", use_container_width=True):
        reset_session_state()
        st.session_state["screen"] = "details"
        st.rerun()

    st.divider()
    col_d, col_c = st.columns(2)
    with col_d:
        st.subheader("Weighted Rubric Dimensions")
        for key, val in (report.get("dimension_scores") or {}).items():
            st.write(f"**{format_cat(key)}:** {val:.1f}%")
            st.progress(max(0.0, min(1.0, float(val) / 100.0)))

    with col_c:
        st.subheader("Category Breakdown")
        for key, val in (report.get("category_scores") or {}).items():
            st.write(f"**{format_cat(key)}:** {val:.1f}%")
            st.progress(max(0.0, min(1.0, float(val) / 100.0)))

    s_col, i_col = st.columns(2)
    with s_col:
        st.subheader("Key Strengths")
        for item in report.get("strengths") or []:
            st.write(f"- {item}")
    with i_col:
        st.subheader("Areas for Improvement")
        for item in report.get("improvements") or []:
            st.write(f"- {item}")

    r_col, p_col = st.columns(2)
    with r_col:
        st.subheader("Suggested Topics to Practise")
        for item in report.get("recommendations") or []:
            st.write(f"- {item}")
    with p_col:
        st.subheader("Concise Preparation Plan")
        for idx, item in enumerate(report.get("preparation_plan") or [], start=1):
            st.write(f"{idx}. {item}")

    st.divider()
    st.subheader("Question-by-Question Feedback")
    for item in report.get("question_feedback") or []:
        title = (
            f"Q{item.get('sequence_number')} · {format_cat(item.get('category', ''))} "
            f"— {item.get('weighted_score', 0):.1f}/100"
        )
        with st.expander(title):
            st.markdown(f"**Question:** {item.get('question_text', '')}")
            st.markdown(f"**Your answer:** {item.get('answer_text', '')}")
            st.markdown(f"**Feedback:** {item.get('feedback', '')}")
            st.caption(f"Dimension ratings (0–5): {item.get('dimension_ratings', {})}")


def _handle_delete_session() -> None:
    if st.session_state.get("session_id"):
        try:
            api_request(f"/sessions/{st.session_state['session_id']}", method="DELETE")
        except ApiClientError:
            pass
    auth_user = st.session_state.get("auth_user")
    reset_session_state()
    st.session_state["auth_user"] = auth_user
    st.session_state["screen"] = "details"
    st.session_state["flash_info"] = "Your session and associated data have been deleted."
    st.rerun()


def _handle_logout() -> None:
    st.session_state["auth_user"] = None
    reset_session_state()
    st.rerun()


def main() -> None:
    st.set_page_config(
        page_title="AI Interviewer — AI Mock Interview Practice",
        page_icon="✨",
        layout="wide",
    )
    init_state()

    action = st.query_params.get("action")
    if action:
        st.query_params.clear()
        if action == "demo":
            st.session_state["auth_user"] = create_demo_user()
            st.session_state["screen"] = "details"
        elif action == "login":
            st.session_state["screen"] = "login"
        elif action == "signup":
            st.session_state["screen"] = "signup"
        elif action == "landing":
            st.session_state["screen"] = "landing"
        elif action == "dashboard":
            st.session_state["screen"] = "details" if st.session_state.get("auth_user") else "login"
        st.rerun()

    screen = st.session_state["screen"]

    # Protect interview dashboard screens behind authentication (or demo)
    if screen not in ("landing", "login", "signup") and not st.session_state.get("auth_user"):
        screen = "login"
        st.session_state["screen"] = "login"

    if screen not in ("landing", "login", "signup"):
        render_dashboard_topbar(
            current_screen=screen,
            steps=STEPS,
            step_labels=STEP_LABELS,
            health=fetch_health(),
            auth_user=st.session_state.get("auth_user"),
            session_id=st.session_state.get("session_id"),
            on_delete_session=_handle_delete_session,
            on_logout=_handle_logout,
        )
    render_alerts()

    if screen == "landing":
        screen_landing()
    elif screen == "login":
        render_login_page(
            on_authenticated=_complete_auth,
            on_go_signup=lambda: (st.session_state.__setitem__("screen", "signup"), st.rerun()),
            on_go_landing=lambda: (st.session_state.__setitem__("screen", "landing"), st.rerun()),
        )
    elif screen == "signup":
        render_signup_page(
            on_authenticated=_complete_auth,
            on_go_login=lambda: (st.session_state.__setitem__("screen", "login"), st.rerun()),
            on_go_landing=lambda: (st.session_state.__setitem__("screen", "landing"), st.rerun()),
        )
    elif screen == "details":
        screen_details()
    elif screen == "upload":
        screen_upload()
    elif screen == "profile":
        screen_profile()
    elif screen == "mode":
        screen_mode()
    elif screen == "interview":
        screen_interview()
    elif screen == "results":
        screen_results()
    else:
        screen_landing()


if __name__ == "__main__":
    main()
