import streamlit as st

from auth import login, validate_session, logout


# ==================================================
# WELCOME SCREEN STYLING
# ==================================================

def welcome_style():

    st.markdown("""
<style>

[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"] {
    display: none;
}

[data-testid="stHeader"] {
    background: #FFFCF7;
}

.stApp {
    background: #FFFCF7;
}

.welcome-logo {
    font-family: Georgia, serif;
    font-size: 72px;
    letter-spacing: 14px;
    color: #714B56;
    text-align: center;
    margin-top: 10px;
}

.welcome-tagline {
    color: #96717C;
    font-size: 17px;
    font-style: italic;
    text-align: center;
    margin-bottom: 35px;
}

.welcome-heading {
    font-family: Georgia, serif;
    font-size: 34px;
    color: #523D44;
    text-align: center;
}

.welcome-description {
    color: #96717C;
    text-align: center;
    margin-bottom: 30px;
}

.pearl-orb {
    width: 115px;
    height: 115px;
    border-radius: 50%;
    margin: 25px auto;
    background: radial-gradient(
        circle at 30% 25%,
        #FFFFFF 0%,
        #F7DDE7 30%,
        #E1B1C3 65%,
        #B47C90 90%
    );
    box-shadow:
        0 0 35px #E6BFC9,
        0 0 65px #F5E1E5,
        inset -8px -8px 20px #C58DA4;
    animation: pearl-float 4s ease-in-out infinite;
}

@keyframes pearl-float {
    0%, 100% {
        transform: translateY(0);
    }
    50% {
        transform: translateY(-10px);
    }
}

.mode-card {
    background: #FFFFFF;
    border: 1px solid #EBD7DD;
    border-radius: 22px;
    padding: 28px 18px;
    text-align: center;
    min-height: 225px;
    margin-bottom: 12px;
    box-shadow: 0 5px 20px rgba(113, 75, 86, 0.05);
}

.mode-symbol {
    font-size: 34px;
    color: #B47C90;
    margin-bottom: 15px;
}

.mode-title {
    font-family: Georgia, serif;
    color: #523D44;
    font-size: 24px;
    margin-bottom: 12px;
}

.mode-description {
    color: #96717C;
    font-size: 14px;
    line-height: 1.7;
}

.welcome-footer {
    text-align: center;
    color: #96717C;
    font-size: 13px;
    margin-top: 45px;
}

[data-testid="stForm"] {
    background: #FFFFFF;
    border: 1px solid #EBD7DD;
    border-radius: 22px;
    padding: 25px;
}

[data-testid="stButton"] button,
[data-testid="stFormSubmitButton"] button {
    border-radius: 12px;
    min-height: 45px;
}

@media (prefers-reduced-motion: reduce) {
    .pearl-orb {
        animation: none;
    }
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# BRAND
# ==================================================

def show_brand():

    st.markdown("""
<div class="pearl-orb"></div>
<div class="welcome-logo">AIVA.</div>
<div class="welcome-tagline">
Your wish is my command.
</div>
""", unsafe_allow_html=True)


# ==================================================
# MODE SELECTION
# ==================================================

def select_mode(mode):

    st.session_state.entry_mode = mode


def welcome_screen():

    welcome_style()
    show_brand()

    st.markdown("""
<div class="welcome-heading">
Welcome to AIVA
</div>
<div class="welcome-description">
Choose your experience to continue.
</div>
""", unsafe_allow_html=True)

    personal, professor, demo = st.columns(3)

    with personal:

        st.markdown("""
<div class="mode-card">
<div class="mode-symbol">♡</div>
<div class="mode-title">Personal</div>
<div class="mode-description">
A private world of intelligent assistance,
personal memories and everyday organization.
</div>
</div>
""", unsafe_allow_html=True)

        st.button(
            "Enter my space",
            key="personal_entry",
            type="primary",
            width="stretch",
            on_click=select_mode,
            args=("personal",)
        )

        st.caption("Owner authentication required")

    with professor:

        st.markdown("""
<div class="mode-card">
<div class="mode-symbol">◇</div>
<div class="mode-title">Professor</div>
<div class="mode-description">
Experience Aqsa's personal AI agent
in a dedicated fictional workspace.
</div>
</div>
""", unsafe_allow_html=True)

        st.button(
            "Faculty access",
            key="professor_entry",
            width="stretch",
            on_click=select_mode,
            args=("professor",)
        )

        st.caption("Authorized faculty access")

    with demo:

        st.markdown("""
<div class="mode-card">
<div class="mode-symbol">✦</div>
<div class="mode-title">Demo</div>
<div class="mode-description">
Discover AIVA and explore how
intelligent assistance can simplify life.
</div>
</div>
""", unsafe_allow_html=True)

        if st.button(
            "Explore AIVA",
            key="demo_entry",
            width="stretch"
        ):

            st.session_state.auth_token = None
            st.session_state.guest_access = True
            st.session_state.active_experience = "demo"
            st.session_state.entry_mode = "demo"
            st.session_state.operating_mode = "Demo"
            st.session_state.page = "Overview"
            st.session_state.conversation = None
            st.session_state.conversation_mode = None

            st.rerun()

        st.caption("No password required")

    st.markdown("""
<div class="welcome-footer">
Private by design. Powered by local intelligence.
<br><br>
Be the DIVA, leave the rest to AIVA.
</div>
""", unsafe_allow_html=True)


# ==================================================
# PERSONAL AND PROFESSOR LOGIN
# ==================================================

def login_screen(mode):

    welcome_style()

    if st.button("← Back to welcome"):

        st.session_state.entry_mode = None
        st.rerun()

    show_brand()

    is_personal = mode == "personal"

    username = (
        "owner"
        if is_personal
        else "professor"
    )

    expected_role = (
        "owner"
        if is_personal
        else "professor"
    )

    left, center, right = st.columns([1, 1.4, 1])

    with center:

        if is_personal:

            st.markdown("""
<div class="welcome-heading">
Welcome home, Diva.
</div>
<div class="welcome-description">
Your private personal concierge awaits.
</div>
""", unsafe_allow_html=True)

        else:

            st.markdown("""
<div class="welcome-heading">
Welcome, Professor.
</div>
<div class="welcome-description">
I'm AIVA, Aqsa's personal AI agent.
<br>
I'm delighted to assist you today.
</div>
""", unsafe_allow_html=True)

        with st.form(
            "login_" + mode,
            clear_on_submit=True
        ):

            st.text_input(
                "Username",
                value=username,
                disabled=True
            )

            password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter your password"
            )

            submitted = st.form_submit_button(
                "Unlock my workspace"
                if is_personal
                else "Continue to AIVA",
                type="primary",
                width="stretch"
            )

        if submitted:

            if not password:

                st.warning("Please enter your password.")
                return

            result = login(username, password)

            if result.get("status") != "authenticated":

                st.error(
                    result.get(
                        "message",
                        "Unable to sign in."
                    )
                )

                return

            token = result.get("session_token")

            session = (
                validate_session(token)
                if token
                else None
            )

            if (
                not session
                or session.get("role") != expected_role
            ):

                if token:
                    logout(token)

                st.error("Access denied.")
                return

            st.session_state.auth_token = token
            st.session_state.guest_access = False
            st.session_state.active_experience = mode
            st.session_state.page = "Overview"

            st.session_state.operating_mode = (
                "Personal"
                if is_personal
                else "Professor"
            )

            st.session_state.conversation = None
            st.session_state.conversation_mode = None

            st.rerun()

        if is_personal:

            st.caption(
                "Your personal workspace is password protected."
            )

        else:

            st.caption(
                "Faculty access uses fictional records only."
            )


# ==================================================
# ENTRY SCREEN ROUTER
# ==================================================

def show_entry():

    if "entry_mode" not in st.session_state:

        st.session_state.entry_mode = None

    mode = st.session_state.entry_mode

    if mode in {"personal", "professor"}:

        login_screen(mode)

    else:

        welcome_screen()