"""Blue-and-white conversational SaaS dashboard UI matching the target layout."""

from __future__ import annotations

import html
import time
from collections.abc import Callable
from typing import Any

import streamlit as st

from auth import AuthUser

# Crisp blue square target/reticle brand icon (matches reference screenshot)
BRAND_LOGO_SVG = (
    '<svg viewBox="0 0 38 38" width="38" height="38" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    '<rect width="38" height="38" rx="10" fill="#2563EB"/>'
    '<circle cx="19" cy="19" r="5.5" fill="none" stroke="#FFFFFF" stroke-width="2"/>'
    '<path d="M19 10v3.5M19 24.5V28M10 19h3.5M24.5 19H28" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round"/>'
    '</svg>'
)

# Priya's blue 'P' circular avatar
PRIYA_AVATAR_HTML = '<div class="chat-avatar priya-av" aria-hidden="true">P</div>'

# Candidate's outline user-icon circular avatar
USER_AVATAR_SVG = (
    '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="#475569" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>'
    '<circle cx="12" cy="7" r="4"/>'
    '</svg>'
)

_DASHBOARD_CSS = """
<style>
  [data-testid="stSidebar"],
  [data-testid="collapsedControl"],
  #MainMenu,
  header[data-testid="stHeader"],
  footer {
    display: none !important;
  }

  html, body, [data-testid="stAppViewContainer"], .stApp {
    background: #F4F7FB !important;
    color: #0F172A !important;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif !important;
  }

  /* Centered white SaaS card shell */
  .block-container {
    width: calc(100% - 2rem) !important;
    max-width: 780px !important;
    margin: 1.5rem auto 2.5rem !important;
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 20px !important;
    padding: 1.35rem 1.75rem 1.75rem !important;
    box-shadow: 0 12px 36px rgba(15, 23, 42, 0.06) !important;
    box-sizing: border-box !important;
  }

  /* Do NOT override `span` font-family globally so Streamlit Material icons keep their icon font */
  h1, h2, h3, h4, p, li, label {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
  }

  .stMarkdown h1, .stMarkdown h2, .stMarkdown h3 {
    color: #0F172A !important;
    letter-spacing: -0.02em !important;
  }

  .stMarkdown p, .stMarkdown li {
    color: #475569 !important;
  }

  [data-testid="stCaptionContainer"] p {
    color: #94A3B8 !important;
  }

  /* Top Header Bar inside card */
  .dash-header-wrap {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-bottom: 1rem;
    border-bottom: 1px solid #F1F5F9;
    margin-bottom: 0.75rem;
    gap: 12px;
    flex-wrap: wrap;
  }

  .dash-brand {
    display: inline-flex;
    align-items: center;
    gap: 12px;
  }

  .dash-brand-title {
    font-size: 1.05rem;
    font-weight: 700;
    color: #0F172A;
    line-height: 1.2;
  }

  .dash-online-row {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    color: #475569;
    margin-top: 2px;
  }

  .online-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #10B981;
    display: inline-block;
  }

  .offline-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #EF4444;
    display: inline-block;
  }

  .dash-user-pill {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    color: #1E293B;
    padding: 6px 13px;
    border-radius: 999px;
    font-size: 0.82rem;
    font-weight: 600;
    white-space: nowrap;
  }

  .dash-intro {
    font-size: 0.98rem;
    color: #475569;
    margin: 0.45rem 0 0.75rem;
    line-height: 1.5;
  }

  .dash-quota-pill {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    color: #334155;
    padding: 5px 13px;
    border-radius: 999px;
    font-size: 0.82rem;
    margin-bottom: 1.15rem;
  }

  .dash-quota-pill strong {
    color: #0F172A;
    font-weight: 700;
  }

  /* Compact step bar */
  .dash-stepper {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
    margin-bottom: 1rem;
  }

  .step-pill {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 3px 10px;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 600;
    color: #64748B;
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
  }

  .step-pill.active {
    background: #EFF6FF;
    color: #2563EB;
    border-color: #BFDBFE;
  }

  .step-pill.done {
    background: #ECFDF5;
    color: #047857;
    border-color: #A7F3D0;
  }

  /* Conversational Chat Bubbles */
  .chat-row {
    display: flex;
    align-items: flex-start;
    gap: 11px;
    margin-bottom: 14px;
  }

  .chat-row.user {
    flex-direction: row-reverse;
  }

  .chat-avatar {
    width: 34px;
    height: 34px;
    border-radius: 50%;
    flex-shrink: 0;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    margin-top: 4px;
  }

  .chat-avatar.priya-av {
    background: #2563EB;
    color: #FFFFFF;
    font-weight: 700;
    font-size: 0.85rem;
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.28);
  }

  .chat-avatar.user-av {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
  }

  .chat-bubble {
    max-width: 80%;
    border-radius: 14px;
    padding: 0.72rem 1rem;
    font-size: 0.94rem;
    line-height: 1.5;
  }

  .chat-bubble.priya {
    background: #F1F5F9;
    color: #0F172A;
    border: 1px solid #E2E8F0;
  }

  .chat-bubble.priya.active-q {
    background: #F1F5F9;
    border: 1px solid #CBD5E1;
  }

  .chat-bubble.user {
    background: #2563EB;
    color: #FFFFFF;
    box-shadow: 0 6px 16px rgba(37, 99, 235, 0.22);
    font-weight: 500;
  }

  .chat-sender-priya {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    color: #2563EB;
    margin-bottom: 3px;
  }

  .chat-tag {
    background: #DBEAFE;
    color: #1D4ED8;
    padding: 1px 7px;
    border-radius: 999px;
    font-size: 0.68rem;
    text-transform: none;
    letter-spacing: 0;
  }

  .helper-hint {
    font-size: 0.84rem;
    color: #94A3B8;
    margin: -4px 0 12px 45px;
  }

  /* Typing dots */
  .typing-dots {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    margin-left: 6px;
  }

  .typing-dots span {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #2563EB;
    display: inline-block;
    animation: priyaBounce 1.1s infinite ease-in-out both;
  }

  .typing-dots span:nth-child(2) { animation-delay: 0.16s; }
  .typing-dots span:nth-child(3) { animation-delay: 0.32s; }

  @keyframes priyaBounce {
    0%, 80%, 100% { transform: scale(0.5); opacity: 0.4; }
    40% { transform: scale(1); opacity: 1; }
  }

  /* Native Streamlit widgets styled to match card */
  [data-testid="stForm"] {
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 14px !important;
    padding: 0.55rem 0.65rem !important;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03) !important;
  }

  [data-testid="stWidgetLabel"] p,
  [data-testid="stWidgetLabel"] label,
  [data-testid="stCheckbox"] label span,
  [data-testid="stRadio"] label span {
    color: #0F172A !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
  }

  [data-testid="stTextInput"] input,
  [data-testid="stTextArea"] textarea {
    background-color: #FFFFFF !important;
    color: #0F172A !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 10px !important;
  }

  [data-testid="stTextInput"] input:focus,
  [data-testid="stTextArea"] textarea:focus {
    border-color: #2563EB !important;
    box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.14) !important;
  }

  [data-testid="stTextInput"] div[data-baseweb="input"],
  [data-testid="stTextArea"] div[data-baseweb="textarea"] {
    background-color: transparent !important;
    border: none !important;
  }

  [data-testid="stSelectbox"] div[data-baseweb="select"] > div {
    background-color: #F8FAFC !important;
    color: #0F172A !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 10px !important;
  }

  [data-testid="stFileUploaderDropzone"] {
    background-color: #EFF6FF !important;
    border: 2px dashed #93C5FD !important;
    border-radius: 14px !important;
    color: #0F172A !important;
  }

  [data-testid="stFileUploaderDropzone"] span,
  [data-testid="stFileUploaderDropzone"] small {
    color: #334155 !important;
  }

  [data-testid="stMetric"] {
    background: #F8FAFC !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 14px !important;
    padding: 0.9rem 1rem !important;
  }

  [data-testid="stMetricValue"] {
    color: #2563EB !important;
    font-weight: 800 !important;
  }

  [data-testid="stMetricLabel"] p {
    color: #64748B !important;
    font-weight: 600 !important;
  }

  [data-testid="stExpander"] {
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 12px !important;
  }

  [data-testid="stExpander"] summary p {
    color: #0F172A !important;
    font-weight: 600 !important;
  }

  [data-testid="stProgress"] > div > div > div {
    background-color: #2563EB !important;
  }

  div.stButton > button[kind="primary"],
  div[data-testid="stFormSubmitButton"] > button,
  button[kind="primary"],
  button[kind="primaryFormSubmit"],
  button[data-testid="stBaseButton-primary"],
  button[data-testid="stBaseButton-primaryFormSubmit"],
  div.stDownloadButton > button[kind="primary"] {
    background-color: #2563EB !important;
    border: 1px solid #2563EB !important;
    color: #FFFFFF !important;
    border-radius: 10px !important;
    font-weight: 700 !important;
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.22) !important;
  }

  div.stButton > button[kind="primary"]:hover,
  div[data-testid="stFormSubmitButton"] > button:hover,
  button[kind="primary"]:hover,
  button[kind="primaryFormSubmit"]:hover,
  button[data-testid="stBaseButton-primary"]:hover,
  button[data-testid="stBaseButton-primaryFormSubmit"]:hover,
  div.stDownloadButton > button[kind="primary"]:hover {
    background-color: #1D4ED8 !important;
    border-color: #1D4ED8 !important;
  }

  div.stButton > button[kind="secondary"],
  div[data-testid="stFormSubmitButton"] > button[kind="secondary"] {
    background-color: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    color: #334155 !important;
    border-radius: 999px !important;
    font-weight: 600 !important;
    font-size: 0.82rem !important;
    white-space: nowrap !important;
  }

  div.stButton > button[kind="secondary"]:hover,
  div[data-testid="stFormSubmitButton"] > button[kind="secondary"]:hover {
    background-color: #EFF6FF !important;
    border-color: #2563EB !important;
    color: #2563EB !important;
  }
</style>
"""


def _flatten(raw: str) -> str:
    return "\n".join(line.strip() for line in raw.splitlines() if line.strip())


def inject_dashboard_theme() -> None:
    """Apply the clean white-card SaaS theme across all dashboard screens."""
    st.markdown(_flatten(_DASHBOARD_CSS), unsafe_allow_html=True)


def render_dashboard_topbar(
    *,
    current_screen: str,
    steps: list[str],
    step_labels: dict[str, str],
    health: dict[str, Any] | None,
    auth_user: AuthUser | None,
    session_id: str | None,
    on_delete_session: Callable[[], None],
    on_logout: Callable[[], None],
) -> None:
    """Render clean card header with Priya status, user pill, and compact account actions."""
    inject_dashboard_theme()

    is_online = bool(health and health.get("groq_configured"))
    if is_online:
        status_line = '<span class="online-dot"></span> PRIYA IS ONLINE'
    elif health:
        status_line = '<span class="offline-dot"></span> GROQ NOT CONFIGURED'
    else:
        status_line = '<span class="offline-dot"></span> BACKEND OFFLINE'

    if auth_user is not None:
        user_label = "Guest demo" if auth_user.is_demo else html.escape(auth_user.full_name)
        user_pill = f'<span class="dash-user-pill">{USER_AVATAR_SVG} {user_label}</span>'
    else:
        user_pill = ""

    header_left, header_right = st.columns([2.1, 1.9], vertical_alignment="center")
    with header_left:
        brand_html = f"""
        <div class="dash-brand">
          {BRAND_LOGO_SVG}
          <div>
            <div class="dash-brand-title">AI Interviewer</div>
            <div class="dash-online-row">{status_line}</div>
          </div>
        </div>
        """
        st.markdown(_flatten(brand_html), unsafe_allow_html=True)

    with header_right:
        c_pill, c_act = st.columns([1.35, 1.0], vertical_alignment="center")
        with c_pill:
            if user_pill:
                st.markdown(_flatten(f'<div style="text-align:right;">{user_pill}</div>'), unsafe_allow_html=True)
        with c_act:
            if session_id:
                if st.button("Reset", type="secondary", use_container_width=True, key="top_del_sess"):
                    on_delete_session()
            else:
                if st.button("Log out", type="secondary", use_container_width=True, key="top_logout"):
                    on_logout()

    st.markdown('<div style="border-top:1px solid #F1F5F9;margin:0.65rem 0 0.75rem;"></div>', unsafe_allow_html=True)

    if current_screen != "details":
        current_idx = steps.index(current_screen) if current_screen in steps else 1
        pills = []
        for idx, step in enumerate(steps):
            if step == "landing":
                continue
            cls = "done" if idx < current_idx else ("active" if idx == current_idx else "")
            prefix = "&#10003; " if idx < current_idx else ""
            pills.append(f'<span class="step-pill {cls}">{prefix}{html.escape(step_labels[step])}</span>')
        st.markdown(_flatten(f'<div class="dash-stepper">{"".join(pills)}</div>'), unsafe_allow_html=True)


def render_onboarding_intro() -> None:
    """Render the intro line and free avatar minutes pill matching the reference."""
    intro_html = """
    <div>
      <p class="dash-intro">Practise a real interview with an AI video interviewer. It takes about 5 minutes.</p>
      <div class="dash-quota-pill">
        <span>&#9719;</span>
        <span>Free avatar minutes left this month: <strong>20</strong></span>
      </div>
    </div>
    """
    st.markdown(_flatten(intro_html), unsafe_allow_html=True)


def render_priya_bubble(
    text: str,
    *,
    meta: str | None = None,
    active: bool = False,
    helper_hint: str | None = None,
) -> None:
    """Render a message bubble from Priya with her blue 'P' avatar."""
    safe_text = html.escape(text).replace("\n", "<br>")
    tag_html = f'<span class="chat-tag">{html.escape(meta)}</span>' if meta else ""
    active_cls = "active-q" if active else ""
    bubble_html = f"""
    <div class="chat-row">
      {PRIYA_AVATAR_HTML}
      <div class="chat-bubble priya {active_cls}">
        <div class="chat-sender-priya">PRIYA &middot; AI INTERVIEWER {tag_html}</div>
        <div>{safe_text}</div>
      </div>
    </div>
    """
    st.markdown(_flatten(bubble_html), unsafe_allow_html=True)
    if helper_hint:
        st.markdown(f'<div class="helper-hint">{html.escape(helper_hint)}</div>', unsafe_allow_html=True)


def render_candidate_bubble(text: str, *, candidate_name: str = "You") -> None:
    """Render the candidate's blue right-aligned message bubble with user outline icon."""
    safe_text = html.escape(text).replace("\n", "<br>")
    bubble_html = f"""
    <div class="chat-row user">
      <div class="chat-avatar user-av" aria-hidden="true">{USER_AVATAR_SVG}</div>
      <div class="chat-bubble user">
        <div>{safe_text}</div>
      </div>
    </div>
    """
    st.markdown(_flatten(bubble_html), unsafe_allow_html=True)


def show_priya_typing(seconds: float = 1.3) -> None:
    """Display an animated 'Priya is typing...' bubble briefly before showing her reply."""
    slot = st.empty()
    typing_html = f"""
    <div class="chat-row">
      {PRIYA_AVATAR_HTML}
      <div class="chat-bubble priya">
        <div class="chat-sender-priya">PRIYA &middot; AI INTERVIEWER</div>
        <div style="color:#64748B;font-size:0.9rem;">
          Priya is typing<span class="typing-dots"><span></span><span></span><span></span></span>
        </div>
      </div>
    </div>
    """
    slot.markdown(_flatten(typing_html), unsafe_allow_html=True)
    time.sleep(seconds)
    slot.empty()
