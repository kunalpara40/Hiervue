"""Interactive blue-and-white SaaS Login and Sign Up pages for AI Interviewer."""

from __future__ import annotations

from collections.abc import Callable
import re

import streamlit as st

from auth import EMAIL_RE, AuthUser, authenticate_user, create_demo_user, create_user

_AUTH_CSS = """
<style>
  [data-testid="stSidebar"],
  [data-testid="collapsedControl"],
  #MainMenu,
  header[data-testid="stHeader"],
  footer {
    display: none !important;
  }

  html, body, [data-testid="stAppViewContainer"], .stApp {
    background: linear-gradient(135deg, #EFF6FF 0%, #FFFFFF 55%, #EFF6FF 100%) !important;
    color: #0F172A !important;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif !important;
  }

  .block-container {
    max-width: 1040px !important;
    padding-top: 1.75rem !important;
    padding-bottom: 3rem !important;
    padding-left: 1.5rem !important;
    padding-right: 1.5rem !important;
  }

  .auth-topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 1.75rem;
    padding-bottom: 0.9rem;
    border-bottom: 1px solid #E2E8F0;
  }

  .auth-brand {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    text-decoration: none !important;
    color: #0F172A !important;
    font-weight: 800;
    font-size: 1.2rem;
  }

  .auth-brand-mark {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 36px;
    height: 36px;
    border-radius: 10px;
    background: #2563EB;
    color: #FFFFFF;
    font-weight: 800;
    font-size: 0.92rem;
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.25);
  }

  .auth-home-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 7px 14px;
    border-radius: 999px;
    border: 1px solid #CBD5E1;
    background: #FFFFFF;
    color: #0F172A !important;
    text-decoration: none !important;
    font-size: 0.86rem;
    font-weight: 600;
    transition: border-color 0.15s ease, background 0.15s ease;
  }

  .auth-home-pill:hover {
    border-color: #2563EB;
    background: #EFF6FF;
    color: #2563EB !important;
  }

  /* Left SaaS showcase panel */
  .auth-showcase {
    background: linear-gradient(160deg, #0F172A 0%, #1E3A8A 100%);
    color: #FFFFFF;
    border-radius: 18px;
    padding: 2rem;
    box-shadow: 0 18px 40px rgba(15, 23, 42, 0.14);
  }

  .auth-showcase-badge {
    display: inline-block;
    background: rgba(59, 130, 246, 0.25);
    border: 1px solid rgba(147, 197, 253, 0.4);
    color: #BFDBFE;
    font-size: 0.76rem;
    font-weight: 600;
    padding: 4px 12px;
    border-radius: 999px;
    margin-bottom: 1rem;
  }

  .auth-showcase h2 {
    font-size: 1.65rem;
    line-height: 1.25;
    font-weight: 800;
    margin: 0 0 0.75rem;
    color: #FFFFFF;
  }

  .auth-showcase p {
    color: #CBD5E1;
    font-size: 0.94rem;
    margin: 0 0 1.35rem;
  }

  .auth-perk {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    margin-bottom: 0.85rem;
    font-size: 0.9rem;
    color: #E2E8F0;
  }

  .auth-perk-icon {
    width: 22px;
    height: 22px;
    border-radius: 6px;
    background: #2563EB;
    color: #FFFFFF;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 0.75rem;
    font-weight: 800;
    flex-shrink: 0;
    margin-top: 2px;
  }

  .auth-demo-card {
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(147, 197, 253, 0.25);
    border-radius: 12px;
    padding: 0.95rem 1rem;
    margin-top: 1.3rem;
  }

  .auth-demo-card strong {
    display: block;
    color: #FFFFFF;
    font-size: 0.9rem;
    margin-bottom: 0.25rem;
  }

  .auth-demo-card span {
    color: #CBD5E1;
    font-size: 0.82rem;
  }

  .auth-card-head h1 {
    font-size: 1.55rem;
    font-weight: 800;
    color: #0F172A;
    margin: 0 0 0.25rem;
    letter-spacing: -0.02em;
  }

  .auth-card-head p {
    font-size: 0.92rem;
    color: #64748B;
    margin: 0 0 1rem;
  }

  .pwd-meter-track {
    height: 7px;
    background: #E2E8F0;
    border-radius: 999px;
    overflow: hidden;
    margin: 6px 0 8px;
  }

  .pwd-meter-fill {
    height: 100%;
    border-radius: 999px;
    transition: width 0.2s ease, background-color 0.2s ease;
  }

  .pwd-checks {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 6px 12px;
    font-size: 0.78rem;
    margin-bottom: 0.5rem;
  }

  .pwd-ok { color: #059669; font-weight: 600; }
  .pwd-no { color: #64748B; }

  /* Right-column white card container (supports multiple Streamlit versions) */
  [data-testid="stVerticalBlockBorderWrapper"],
  [data-testid="stColumn"]:last-child > div > [data-testid="stVerticalBlock"] {
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 18px !important;
    padding: 1.35rem 1.45rem !important;
    box-shadow: 0 16px 38px rgba(15, 23, 42, 0.07) !important;
  }

  /* Force crisp light-mode typography & inputs inside auth widgets */
  [data-testid="stWidgetLabel"] p,
  [data-testid="stWidgetLabel"] label,
  [data-testid="stCheckbox"] label span,
  [data-testid="stExpander"] summary p {
    color: #0F172A !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
  }

  [data-testid="stCaptionContainer"] p {
    color: #64748B !important;
  }

  [data-testid="stTextInput"] input {
    background-color: #F8FAFC !important;
    color: #0F172A !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 10px !important;
    padding: 0.6rem 0.8rem !important;
  }

  [data-testid="stTextInput"] input:focus {
    background-color: #FFFFFF !important;
    border-color: #2563EB !important;
    box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.16) !important;
  }

  [data-testid="stTextInput"] div[data-baseweb="input"] {
    background-color: transparent !important;
    border: none !important;
  }

  [data-testid="stExpander"] {
    background: #F8FAFC !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 10px !important;
  }

  /* Primary & Secondary buttons */
  div.stButton > button[kind="primary"],
  div[data-testid="stFormSubmitButton"] > button,
  button[kind="primary"],
  button[kind="primaryFormSubmit"],
  button[data-testid="stBaseButton-primary"],
  button[data-testid="stBaseButton-primaryFormSubmit"] {
    background-color: #2563EB !important;
    border: 1px solid #2563EB !important;
    color: #FFFFFF !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    padding: 0.55rem 1.1rem !important;
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.22) !important;
  }

  div.stButton > button[kind="primary"]:hover,
  div[data-testid="stFormSubmitButton"] > button:hover,
  button[kind="primary"]:hover,
  button[kind="primaryFormSubmit"]:hover,
  button[data-testid="stBaseButton-primary"]:hover,
  button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
    background-color: #1D4ED8 !important;
    border-color: #1D4ED8 !important;
  }

  div.stButton > button[kind="secondary"] {
    background-color: #FFFFFF !important;
    border: 1px solid #CBD5E1 !important;
    color: #0F172A !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    padding: 0.55rem 1.1rem !important;
  }

  div.stButton > button[kind="secondary"]:hover {
    background-color: #EFF6FF !important;
    border-color: #2563EB !important;
    color: #2563EB !important;
  }
</style>
"""


def _flatten(raw: str) -> str:
    return "\n".join(line.strip() for line in raw.splitlines() if line.strip())


def _password_strength(password: str) -> tuple[int, str, str, dict[str, bool]]:
    checks = {
        "8+ characters": len(password) >= 8,
        "Upper & lowercase": bool(re.search(r"[A-Z]", password) and re.search(r"[a-z]", password)),
        "Contains a number": bool(re.search(r"\d", password)),
        "Special character": bool(re.search(r"[^A-Za-z0-9]", password)),
    }
    score = sum(1 for passed in checks.values() if passed)
    if not password:
        return 0, "Enter a password", "#CBD5E1", checks
    if score <= 1:
        return 25, "Weak", "#DC2626", checks
    if score == 2:
        return 50, "Fair", "#D97706", checks
    if score == 3:
        return 75, "Good", "#2563EB", checks
    return 100, "Strong", "#059669", checks


def _render_topbar() -> None:
    st.markdown(_flatten(_AUTH_CSS), unsafe_allow_html=True)
    topbar = """
    <div class="auth-topbar">
      <a href="?action=landing" target="_self" class="auth-brand">
        <span class="auth-brand-mark">AI</span>
        <span>AI Interviewer</span>
      </a>
      <a href="?action=landing" target="_self" class="auth-home-pill">&larr; Back to Home</a>
    </div>
    """
    st.markdown(_flatten(topbar), unsafe_allow_html=True)


def _render_showcase() -> None:
    html = """
    <div class="auth-showcase">
      <div class="auth-showcase-badge">Your Personal AI Interview Coach</div>
      <h2>Practice Smarter. Interview Better. Get Hired.</h2>
      <p>
        Log in or create a free account to save your sessions, upload your resume,
        and get personalized interview scorecards.
      </p>
      <div class="auth-perk">
        <span class="auth-perk-icon">&#10003;</span>
        <span><strong>Resume-Aware Questions:</strong> Tailored to your projects, skills, and target role.</span>
      </div>
      <div class="auth-perk">
        <span class="auth-perk-icon">&#10003;</span>
        <span><strong>Video &amp; Text Modes:</strong> Practice with an AI avatar or interactive chat.</span>
      </div>
      <div class="auth-perk">
        <span class="auth-perk-icon">&#10003;</span>
        <span><strong>Actionable Scorecard:</strong> Scores, missing skills, and a recommended next project.</span>
      </div>
      <div class="auth-demo-card">
        <strong>Visiting as HR or a Reviewer?</strong>
        <span>Use the one-click <em>Try Demo</em> button to test the complete platform instantly without signing up.</span>
      </div>
    </div>
    """
    st.markdown(_flatten(html), unsafe_allow_html=True)


def _render_login_panel(
    *,
    on_authenticated: Callable[[AuthUser], None],
    on_switch_signup: Callable[[], None],
) -> None:
    head = """
    <div class="auth-card-head">
      <h1>Welcome back</h1>
      <p>Sign in with your registered email and password.</p>
    </div>
    """
    st.markdown(_flatten(head), unsafe_allow_html=True)

    default_email = st.session_state.get("remembered_email", "")
    email = st.text_input(
        "Email address",
        value=default_email,
        placeholder="you@example.com",
        key="login_email_input",
    )
    if email.strip():
        if EMAIL_RE.match(email.strip()):
            st.caption("✓ Valid email format")
        else:
            st.caption("⚠️ Please enter a valid email (e.g. name@domain.com)")

    password = st.text_input(
        "Password",
        type="password",
        placeholder="Enter your password",
        key="login_password_input",
    )
    remember = st.checkbox("Remember my email", value=bool(default_email), key="login_remember")

    if st.button("Log In", type="primary", use_container_width=True, key="btn_login_submit"):
        ok, message, user = authenticate_user(email, password)
        if ok and user is not None:
            st.session_state["remembered_email"] = email.strip() if remember else ""
            on_authenticated(user)
        else:
            st.error(message)

    with st.expander("Forgot password?"):
        st.caption(
            "This local MVP stores salted password hashes in SQLite without email reset. "
            "You can create a new account with another email or use Try Demo for instant access."
        )

    st.divider()
    st.caption("**One-Click HR / Guest Preview**")
    if st.button("Try Demo (No Account Needed)", type="secondary", use_container_width=True, key="btn_login_demo"):
        on_authenticated(create_demo_user())

    if st.button("New here? Create an account →", use_container_width=True, key="btn_goto_signup"):
        on_switch_signup()


def _render_signup_panel(
    *,
    on_authenticated: Callable[[AuthUser], None],
    on_switch_login: Callable[[], None],
) -> None:
    head = """
    <div class="auth-card-head">
      <h1>Create your account</h1>
      <p>Start practicing role-specific AI interviews in minutes.</p>
    </div>
    """
    st.markdown(_flatten(head), unsafe_allow_html=True)

    full_name = st.text_input(
        "Full name",
        max_chars=120,
        placeholder="e.g., Priya Sharma",
        key="signup_name_input",
    )
    email = st.text_input(
        "Email address",
        max_chars=180,
        placeholder="you@example.com",
        key="signup_email_input",
    )
    if email.strip():
        if EMAIL_RE.match(email.strip()):
            st.caption("✓ Valid email format")
        else:
            st.caption("⚠️ Please enter a valid email address")

    password = st.text_input(
        "Password",
        type="password",
        placeholder="At least 8 characters",
        key="signup_password_input",
    )

    pct, label, color, checks = _password_strength(password)
    if password:
        checks_html = "".join(
            f'<div class="{"pwd-ok" if ok else "pwd-no"}">{"✓" if ok else "○"} {name}</div>'
            for name, ok in checks.items()
        )
        meter_html = f"""
        <div>
          <div style="display:flex;justify-content:space-between;font-size:0.78rem;font-weight:600;color:{color};">
            <span>Password strength</span><span>{label}</span>
          </div>
          <div class="pwd-meter-track">
            <div class="pwd-meter-fill" style="width:{pct}%;background:{color};"></div>
          </div>
          <div class="pwd-checks">{checks_html}</div>
        </div>
        """
        st.markdown(_flatten(meter_html), unsafe_allow_html=True)

    confirm_password = st.text_input(
        "Confirm password",
        type="password",
        placeholder="Re-enter your password",
        key="signup_confirm_input",
    )
    if confirm_password:
        if password == confirm_password:
            st.caption("✓ Passwords match")
        else:
            st.caption("⚠️ Passwords do not match")

    if st.button("Create Account", type="primary", use_container_width=True, key="btn_signup_submit"):
        if password != confirm_password:
            st.error("Passwords do not match. Please re-enter them.")
        else:
            ok, message, user = create_user(full_name, email, password)
            if ok and user is not None:
                st.session_state["remembered_email"] = email.strip()
                on_authenticated(user)
            else:
                st.error(message)

    st.divider()
    if st.button("Already have an account? Log In →", use_container_width=True, key="btn_goto_login"):
        on_switch_login()


def _render_auth_shell(
    *,
    active_tab: str,
    on_authenticated: Callable[[AuthUser], None],
    on_go_login: Callable[[], None],
    on_go_signup: Callable[[], None],
    on_go_landing: Callable[[], None],
) -> None:
    _render_topbar()
    left_col, right_col = st.columns([1.0, 1.15], gap="large")

    with left_col:
        _render_showcase()

    with right_col:
        with st.container(border=True):
            t1, t2 = st.columns(2)
            with t1:
                if st.button(
                    "Log In",
                    type="primary" if active_tab == "login" else "secondary",
                    use_container_width=True,
                    key="tab_login",
                ):
                    if active_tab != "login":
                        on_go_login()
            with t2:
                if st.button(
                    "Sign Up",
                    type="primary" if active_tab == "signup" else "secondary",
                    use_container_width=True,
                    key="tab_signup",
                ):
                    if active_tab != "signup":
                        on_go_signup()

            st.write("")
            if active_tab == "login":
                _render_login_panel(
                    on_authenticated=on_authenticated,
                    on_switch_signup=on_go_signup,
                )
            else:
                _render_signup_panel(
                    on_authenticated=on_authenticated,
                    on_switch_login=on_go_login,
                )


def render_login_page(
    *,
    on_authenticated: Callable[[AuthUser], None],
    on_go_signup: Callable[[], None],
    on_go_landing: Callable[[], None],
) -> None:
    """Render the interactive Login page."""
    _render_auth_shell(
        active_tab="login",
        on_authenticated=on_authenticated,
        on_go_login=lambda: None,
        on_go_signup=on_go_signup,
        on_go_landing=on_go_landing,
    )


def render_signup_page(
    *,
    on_authenticated: Callable[[AuthUser], None],
    on_go_login: Callable[[], None],
    on_go_landing: Callable[[], None],
) -> None:
    """Render the interactive Sign Up page."""
    _render_auth_shell(
        active_tab="signup",
        on_authenticated=on_authenticated,
        on_go_login=on_go_login,
        on_go_signup=lambda: None,
        on_go_landing=on_go_landing,
    )
