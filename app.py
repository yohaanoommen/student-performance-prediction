"""EduPredict AI — Student Performance Prediction & Early Warning System.

Run with:  streamlit run app.py
"""

from html import escape
import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import config, ui  # noqa: E402  (pure Python, no compiled libraries)
from src.safe_imports import is_policy_block, preload  # noqa: E402

st.set_page_config(
    page_title=f"{config.APP_NAME} · Student Performance Intelligence",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)
ui.inject_css()

# Windows Smart App Control can briefly refuse pandas/numpy DLLs while it checks them.
# Retry instead of crashing, and show a clear message if it keeps refusing.
try:
    preload()
    from src import auth  # noqa: E402
    from src.demo_data import seed_demo_data  # noqa: E402
    from src.predict import ModelUnavailable, get_model  # noqa: E402
except ImportError as import_error:
    if not is_policy_block(import_error):
        raise
    st.error(
        "Windows Smart App Control temporarily blocked a library file (pandas / numpy) "
        "while checking it. This is a Windows security check, not a problem with your data. "
        "Click **Retry** — it usually succeeds within a few seconds."
    )
    st.caption(f"Details: {import_error}")
    if st.button("Retry", type="primary"):
        st.rerun()
    st.stop()


@st.cache_resource(show_spinner="Preparing EduPredict AI…")
def bootstrap():
    """One-time setup per server process: schema, signing key, model, demo class."""
    auth.initialize_auth_database()
    auth.ensure_session_key()
    get_model()
    seed_demo_data()
    return True


def teacher_configured():
    from src.database import connect
    with connect() as connection:
        return connection.execute("SELECT 1 FROM users WHERE role='teacher'").fetchone() is not None


def current_user():
    ticket = st.session_state.get("auth_ticket")
    if not ticket:
        return None
    user = auth.resolve_session_ticket(ticket)
    if user is None:
        st.session_state.pop("auth_ticket", None)
    return user


def logout():
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.rerun()


# ------------------------------------------------------------------ login

def _sign_in(role, username, password):
    if not username or not password:
        st.error("Please enter both your username and password.")
        return
    with st.spinner("Verifying credentials…"):
        user = auth.authenticate_user(username, password, expected_role=role)
    if user is None:
        portal = "Student" if role == "student" else "Teacher"
        st.error(f"Invalid credentials for {portal} Login. Check your details and the selected login type.")
        return
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.session_state["auth_ticket"] = auth.issue_session_ticket(user["user_id"])
    st.rerun()


def show_login():
    left, right = st.columns([1.05, 1], gap="large")
    with left:
        features = [
            ("target", "Subject-wise predictions", "Five subjects, each with its own forecast and risk band."),
            ("alert", "Early warning system", "Spot students who need support before final exams."),
            ("chart", "Class analytics", "Interactive dashboards built on stored, real records."),
            ("heart", "Supportive guidance", "Clear, rule-based steps students can act on today."),
        ]
        feats = "".join(
            f'<div class="feat"><div class="fi">{ui.icon(i, 19, "#fff")}</div>'
            f'<div><b>{escape(t)}</b><span>{escape(d)}</span></div></div>'
            for i, t, d in features
        )
        ui.html(
            f'<div class="login-hero"><div class="sb-brand" style="padding:0">'
            f'<div class="sb-logo">{ui.icon("cap", 22, "#fff")}</div>'
            f'<div><div class="sb-title">{config.APP_NAME}</div>'
            f'<div class="sb-sub">{escape(config.CLASS_NAME)}</div></div></div>'
            f'<h1>Every student,<br>seen early.</h1>'
            f'<div class="tag">{escape(config.APP_TAGLINE)}</div>{feats}</div>'
        )

    with right:
        role = st.session_state.get("login_role", "student")
        ui.html('<div class="login-title">Welcome back</div>'
                '<div class="login-sub">Choose how you want to sign in.</div>')
        c1, c2 = st.columns(2)
        if c1.button("Student Login", icon=":material/school:", width="stretch",
                     type="primary" if role == "student" else "secondary", key="pick_student"):
            st.session_state["login_role"] = "student"
            st.rerun()
        if c2.button("Teacher Login", icon=":material/co_present:", width="stretch",
                     type="primary" if role == "teacher" else "secondary", key="pick_teacher"):
            st.session_state["login_role"] = "teacher"
            st.rerun()

        if role == "student":
            tab_in, tab_up = st.tabs(["Sign In", "Create Student Account"])
            with tab_in:
                with st.form("student_login", clear_on_submit=False):
                    username = st.text_input("Username", placeholder="e.g. ananya.nair")
                    password = st.text_input("Password", type="password")
                    submitted = st.form_submit_button("Sign In", type="primary", width="stretch")
                if submitted:
                    _sign_in("student", username, password)
                ui.html('<div class="role-hint">New here? Open <b>Create Student Account</b> above.</div>')
            with tab_up:
                show_registration()
        else:
            with st.form("teacher_login"):
                username = st.text_input("Teacher username")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Sign In to Teacher Portal", type="primary", width="stretch")
            if submitted:
                _sign_in("teacher", username, password)
            if not teacher_configured():
                st.info("No teacher account is configured yet. The project owner can create it "
                        "privately with `python setup_teacher_account.py` (see README).",
                        icon=":material/info:")
            ui.html('<div class="role-hint"><b>Teacher accounts are private.</b> '
                    'There is no public teacher sign-up.</div>')

        ui.note("Local academic demonstration. Predictions come from a model trained on synthetic "
                "data and are indicative only — not official academic decisions.")


def show_registration():
    with st.form("student_register", clear_on_submit=False):
        full_name = st.text_input("Full name", max_chars=100)
        roll = st.text_input("Student ID / Roll Number", max_chars=24, placeholder="e.g. CSE23-041")
        username = st.text_input("Username", max_chars=80,
                                 help="3–80 characters: letters, numbers, dots, underscores or hyphens.")
        c1, c2 = st.columns(2)
        password = c1.text_input("Password", type="password",
                                 help="At least 8 characters, including a letter and a number.")
        confirm = c2.text_input("Confirm password", type="password")
        submitted = st.form_submit_button("Create Student Account", type="primary", width="stretch")
    if not submitted:
        return
    missing = [label for label, value in (("Full name", full_name), ("Student ID", roll),
                                           ("Username", username), ("Password", password))
               if not value or not value.strip()]
    if missing:
        st.error("Please fill in: " + ", ".join(missing) + ".")
        return
    if password != confirm:
        st.error("Passwords do not match.")
        return
    try:
        with st.spinner("Creating your account…"):
            auth.create_student_account(full_name, username, password, roll_number=roll)
    except ValueError as error:
        st.error(str(error))
        return
    except auth.AuthenticationStoreError:
        st.error("The account store is unavailable right now. Please try again.")
        return
    st.success("Account created! Switch to **Sign In** and log in with your new username.",
               icon=":material/check_circle:")
    st.balloons()


# ------------------------------------------------------------------ shell

STUDENT_PAGES = [
    ("Dashboard", ":material/space_dashboard:"),
    ("Predict Performance", ":material/insights:"),
    ("My Subjects", ":material/menu_book:"),
    ("About the Model", ":material/psychology:"),
]
TEACHER_PAGES = [
    ("Class Overview", ":material/space_dashboard:"),
    ("All Students", ":material/groups:"),
    ("Students Needing Help", ":material/crisis_alert:"),
    ("Student Profile", ":material/person_search:"),
    ("Subject Insights", ":material/analytics:"),
    ("About the Model", ":material/psychology:"),
]


def sidebar(user):
    pages = TEACHER_PAGES if user["role"] == "teacher" else STUDENT_PAGES
    names = [p for p, _ in pages]
    if st.session_state.get("page") not in names:
        st.session_state["page"] = names[0]
    with st.sidebar:
        ui.html(
            f'<div class="sb-brand"><div class="sb-logo">{ui.icon("cap", 22, "#fff")}</div>'
            f'<div><div class="sb-title">{config.APP_NAME}</div>'
            f'<div class="sb-sub">Performance intelligence</div></div></div>'
        )
        role_label = "Teacher" if user["role"] == "teacher" else "Student"
        display = user.get("full_name") or user["username"]
        ui.html(f'<div class="sb-user"><b>{escape(display)}</b>'
                f'<span>{role_label} · {escape(config.CLASS_NAME)}</span></div>')
        ui.html('<div class="sb-label">Navigation</div>')
        for name, icon_name in pages:
            if st.button(name, icon=icon_name, key=f"nav_{name}", width="stretch",
                         type="primary" if st.session_state["page"] == name else "secondary"):
                st.session_state["page"] = name
                st.rerun()
        ui.html('<div class="sb-label">Account</div>')
        if st.button("Log out", icon=":material/logout:", key="logout", width="stretch"):
            logout()
    return st.session_state["page"]


def main():
    try:
        bootstrap()
    except ModelUnavailable as error:
        st.error(f"The prediction model could not be loaded: {error}")
        st.stop()
    except auth.AuthenticationStoreError as error:
        st.error(f"The local database is unavailable: {error}")
        st.stop()

    user = current_user()
    if user is None:
        show_login()
        return

    page = sidebar(user)
    if user["role"] == "teacher":
        from src import views_teacher
        views_teacher.render(user, page)
    else:
        from src import views_student
        views_student.render(user, page)


main()
