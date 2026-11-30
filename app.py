import json
from datetime import datetime, date
from html import escape

import pandas as pd
import streamlit as st
from welcome import show_entry
from concierge import render_home
from approval_ui import render_approval_center
from auth import (
    login,
    logout,
    validate_session,
    has_permission,
    create_professor_access,
    revoke_professor_access,
    list_accounts
)

from conversation import AIVAConversation
from data_loader import load_data
from tools import get_schedule
from memory import save_approved_memory, delete_memory
from hitl import get_history as get_approval_history


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="AIVA | Your Personal Assistant",
    page_icon="🎀",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==================================================
# IVORY AND BLUSH THEME
# ==================================================

st.markdown("""
<style>

.stApp {
    background: #FFFCF7;
    color: #523D44;
}

[data-testid="stHeader"],
[data-testid="stBottom"] {
    background: #FFFCF7;
}

[data-testid="stSidebar"] {
    background: #F5E1E5;
    border-right: 1px solid #EBD1D8;
}

[data-testid="stSidebar"] .block-container {
    padding-top: 1.5rem;
}

.block-container {
    max-width: 1250px;
    padding-top: 2.5rem;
    padding-bottom: 2rem;
}

h1, h2, h3 {
    color: #523D44 !important;
    letter-spacing: -0.5px;
}

h1 {
    font-family: Georgia, serif !important;
    font-size: 2.3rem !important;
    font-weight: 400 !important;
}

h2 {
    font-size: 1.4rem !important;
}

h3 {
    font-size: 1.1rem !important;
}

p, li, label {
    color: #523D44;
}

[data-testid="stButton"] button,
[data-testid="stFormSubmitButton"] button {
    border: 1px solid #E6C7D0;
    border-radius: 12px;
    min-height: 42px;
    transition: all 0.2s ease;
}

[data-testid="stButton"] button:hover,
[data-testid="stFormSubmitButton"] button:hover {
    border-color: #B47C90;
    color: #714B56;
    background: #F5E1E5;
}

[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
    gap: 0.4rem;
}

[data-testid="stSidebar"] button {
    min-height: 34px !important;
    width: 100%;
    text-align: left;
    justify-content: flex-start;
    border: none;
    background: transparent;
    padding: 8px 12px;
}

[data-testid="stSidebar"] button:hover {
    background: #EBCDD5;
}

[data-testid="stSidebar"] button[kind="primary"] {
    background: #D9A8B7;
    color: #523D44;
}

[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #EDDFE2;
    border-radius: 18px;
    padding: 22px;
    box-shadow: 0 4px 15px rgba(113, 75, 86, 0.04);
}

[data-testid="stMetricValue"] {
    color: #714B56;
    font-weight: 500;
}

[data-testid="stChatMessage"] {
    background: #F8EDF0;
    border: 1px solid #F0DFE4;
    border-radius: 18px;
    padding: 18px;
}

[data-testid="stChatMessage"] p,
[data-testid="stChatMessage"] li {
    color: #523D44 !important;
}

[data-testid="stChatInput"] {
    border-radius: 18px;
}

[data-testid="stForm"] {
    background: #FFFFFF;
    border: 1px solid #EBD7DD;
    border-radius: 20px;
    padding: 25px;
}

[data-testid="stDataFrame"] {
    border-radius: 12px;
    overflow: hidden;
}

.aiva-logo {
    font-family: Georgia, serif;
    font-size: 42px;
    letter-spacing: 9px;
    color: #714B56;
    margin-bottom: 2px;
}

.aiva-sidebar-caption {
    color: #96717C;
    font-size: 10px;
    letter-spacing: 2px;
    margin-bottom: 20px;
}

.aiva-login-logo {
    font-family: Georgia, serif;
    font-size: 75px;
    letter-spacing: 13px;
    color: #714B56;
    text-align: center;
    margin-top: 35px;
}

.aiva-login-tagline {
    text-align: center;
    color: #96717C;
    font-style: italic;
    margin-bottom: 35px;
}

.aiva-eyebrow {
    color: #96717C;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 2px;
    margin-bottom: 10px;
}

.aiva-hero {
    background: linear-gradient(
        120deg, #F8E9ED, #FDF5F5
    );
    border: 1px solid #EDD6DD;
    border-radius: 24px;
    padding: 30px;
    margin-bottom: 20px;
}

.aiva-hero-title {
    font-family: Georgia, serif;
    font-size: 36px;
    color: #523D44;
    margin-bottom: 8px;
}

.aiva-hero-description {
    color: #96717C;
    font-size: 15px;
}

.aiva-footer {
    text-align: center;
    color: #96717C;
    font-size: 12px;
    padding: 35px 10px 10px;
    letter-spacing: 0.5px;
}

.aiva-card {
    background: #FFFFFF;
    border: 1px solid #EDDFE2;
    border-radius: 16px;
    padding: 18px;
    margin-bottom: 10px;
}

.aiva-card-title {
    color: #523D44;
    font-weight: 600;
    font-size: 16px;
}

.aiva-card-detail {
    color: #96717C;
    font-size: 13px;
    margin-top: 6px;
}

</style>
""", unsafe_allow_html=True)



st.markdown("""
<style>

[data-testid="stSidebar"] {
    background: #432B39 !important;
    border-right: 1px solid #654355 !important;
}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] small,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
    color: #FFFFFF !important;
}

[data-testid="stSidebar"] .aiva-logo {
    color: #FFFFFF !important;
}

[data-testid="stSidebar"] .aiva-sidebar-caption {
    color: #E8C5D0 !important;
}

[data-testid="stSidebar"] button {
    color: #FFFFFF !important;
    background: #432B39 !important;
    border-radius: 10px !important;
}

[data-testid="stSidebar"] button:hover {
    color: #FFFFFF !important;
    background: #674354 !important;
}

[data-testid="stSidebar"] button[kind="primary"] {
    background: #805065 !important;
    color: #FFFFFF !important;
    border: 1px solid #A57589 !important;
}

[data-testid="stSidebar"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] input {
    background: #FFFFFF !important;
    color: #432B39 !important;
}

[data-testid="stSidebar"] [data-baseweb="select"] span {
    color: #432B39 !important;
}

[data-testid="stSidebar"] hr {
    border-color: #805065 !important;
}

[data-testid="stChatMessage"] {
    background: #492C38 !important;
    border: 1px solid #674354 !important;
}

[data-testid="stChatMessage"] p,
[data-testid="stChatMessage"] li,
[data-testid="stChatMessage"] span,
[data-testid="stChatMessage"] h1,
[data-testid="stChatMessage"] h2,
[data-testid="stChatMessage"] h3 {
    color: #FFFFFF !important;
}

[data-testid="stChatMessage"] pre {
    background: #30202B !important;
    color: #FFFFFF !important;
}

[data-testid="stChatInput"] textarea {
    color: #432B39 !important;
    background: #FFFFFF !important;
}

[data-testid="stChatInput"] textarea::placeholder {
    color: #805065 !important;
}

button[kind="primary"] {
    background: #674354 !important;
    color: #FFFFFF !important;
}

button[kind="primary"] p {
    color: #FFFFFF !important;
}

</style>
""", unsafe_allow_html=True)

# ==================================================
# SESSION STATE
# ==================================================

defaults = {
    "auth_token": None,
    "guest_access": False,
    "conversation": None,
    "conversation_mode": None,
    "page": "Overview",
    "operating_mode": "Personal"
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


def navigate(page):
    st.session_state.page = page


def sign_out():
    token = st.session_state.get("auth_token")

    if token:
        logout(token)

    st.session_state.clear()
    st.rerun()


# ==================================================
# LOGIN SCREEN
# ==================================================

def login_screen():

    st.markdown("""
        <div class="aiva-login-logo">AIVA.</div>
        <div class="aiva-login-tagline">
            Be the DIVA, leave the rest to AIVA.
        </div>
    """, unsafe_allow_html=True)

    left, center, right = st.columns([1, 1.4, 1])

    with center:

        st.markdown("## Welcome to your space")

        st.caption(
            "Your life, beautifully organized."
        )

        with st.form("login_form", clear_on_submit=True):

            username = st.text_input("Username")

            password = st.text_input(
                "Password",
                type="password"
            )

            submitted = st.form_submit_button(
                "Sign in",
                type="primary",
                width="stretch"
            )

        if submitted:

            result = login(username, password)

            if result["status"] == "authenticated":

                st.session_state.auth_token = (
                    result["session_token"]
                )

                st.session_state.guest_access = False
                st.session_state.page = "Overview"

                st.rerun()

            else:
                st.error(
                    result.get("message", "Login failed.")
                )

        st.write("")

        if st.button(
            "Explore demonstration",
            width="stretch"
        ):

            st.session_state.guest_access = True
            st.session_state.page = "Overview"

            st.rerun()

        st.caption(
            "Private workspace · Local AI · Secure sign-in"
        )


# ==================================================
# AUTHENTICATION
# ==================================================

token = st.session_state.auth_token

session = validate_session(token) if token else None

if token and session is None:

    st.session_state.clear()
    st.rerun()

if session is None and not st.session_state.guest_access:

    show_entry()
    st.stop()


role = session["role"] if session else "guest"

is_owner = (
    role == "owner"
    and has_permission(token, "view_personal")
)

is_professor = (
    role == "professor"
    and has_permission(token, "view_professor")
)

can_chat = is_owner or is_professor

memory_permission = (
    "manage_professor_memory"
    if is_professor
    else "manage_memory"
)

if session and role not in {"owner", "professor", "demo"}:

    st.error("Access denied.")
    st.stop()


# ==================================================
# SIDEBAR
# ==================================================

pages = {
    "Overview": "⌂",
    "Ask AIVA": "✦",
    "Academic Planner": "▤",
    "Work Planner": "▣",
    "Daily Planner": "◷",
    "My Finances": "$",
    "Travel Planner": "↗",
    "Wellness": "♡"
}

if can_chat:

    pages.update({
        "Knows Me": "◇",
        "Approval Center": "✓"
    })

if is_owner:

    pages["Settings"] = "⚙"

if st.session_state.page not in pages:
    st.session_state.page = "Overview"


with st.sidebar:

    st.markdown("""
        <div class="aiva-logo">AIVA.</div>
        <div class="aiva-sidebar-caption">
            INTELLIGENT CONCIERGE
        </div>
    """, unsafe_allow_html=True)

    if is_owner:

        st.caption("OWNER ACCESS")

        mode_label = st.selectbox(
            "Workspace",
            ["Personal", "Demo"],
            key="operating_mode"
        )

        mode = mode_label.lower()

    elif role == "professor":

        mode = "professor"
        st.caption("PROFESSOR ACCESS")
        st.caption("Independent fictional workspace")

        if not has_permission(token, "view_professor"):
            st.error("Professor access denied.")
            st.stop()

    else:

        mode = "demo"
        st.caption("DEMONSTRATION ACCESS")

    if mode == "personal":

        if not has_permission(token, "view_personal"):

            st.error("Personal access denied.")
            st.stop()

    if mode == "demo" and session:

        if not has_permission(token, "view_demo"):

            st.error("Demo access denied.")
            st.stop()

    st.divider()
    st.caption("WORKSPACE")

    for name, symbol in pages.items():

        st.button(
            f"{symbol}   {name}",
            key="nav_" + name,
            width="stretch",
            type=(
                "primary"
                if st.session_state.page == name
                else "secondary"
            ),
            on_click=navigate,
            args=(name,)
        )

    st.divider()

    st.caption(f"{mode.title()} workspace")

    if st.button("Sign out", width="stretch"):
        sign_out()


page = st.session_state.page


# ==================================================
# CONVERSATION INITIALIZATION
# ==================================================

if can_chat:

    if (
        st.session_state.conversation is None
        or st.session_state.conversation_mode != mode
    ):

        st.session_state.conversation = (
            AIVAConversation(mode=mode)
        )

        st.session_state.conversation_mode = mode

        st.session_state.show_voice = False

        st.session_state.pop("home_prompt", None)

        st.session_state.pop(
            "voice_reply_" + mode, None
        )

        st.session_state.pop(
            "browser_audio_" + mode, None
        )

        st.session_state.pop(
            "processed_voice_" + mode, None
        )

        st.session_state["voice_epoch_" + mode] = (
            st.session_state.get(
                "voice_epoch_" + mode, 0
            ) + 1
        )

    conversation = st.session_state.conversation

else:
    conversation = None




if can_chat and conversation is not None:

    from memory import (
        named_sessions,
        rename_session,
        delete_named_session
    )

    from datetime import timedelta

    with st.sidebar:

        st.divider()
        st.caption("YOUR CONVERSATIONS")

        if st.button(
            "+ New conversation",
            key="history_new_" + mode,
            width="stretch"
        ):

            conversation.new_chat()

            st.session_state.pop("home_prompt", None)
            st.session_state.pop("voice_reply_" + mode, None)
            st.session_state.pop("browser_audio_" + mode, None)

            st.session_state["voice_epoch_" + mode] = (
                st.session_state.get("voice_epoch_" + mode, 0) + 1
            )

            st.session_state.show_voice = False
            st.session_state.page = "Ask AIVA"

            st.rerun()

        sessions = named_sessions(mode)

        search = st.text_input(
            "Search conversations",
            placeholder="Find a conversation...",
            key="history_search_" + mode
        )

        previous_group = None

        for item in sessions:

            sid = item["session_id"]
            title = item["title"]

            if search and search.casefold() not in title.casefold():
                continue

            try:

                updated = datetime.fromisoformat(
                    item["last_updated"]
                ).astimezone().date()

                if updated == date.today():
                    group = "TODAY"

                elif updated == date.today() - timedelta(days=1):
                    group = "YESTERDAY"

                else:
                    group = updated.strftime("%B %d, %Y")

            except (ValueError, TypeError):
                group = "EARLIER"

            if group != previous_group:

                st.caption(group)

                previous_group = group

            if st.button(
                title,
                key="history_open_" + mode + sid,
                width="stretch",
                type=(
                    "primary"
                    if sid == conversation.session_id
                    else "secondary"
                )
            ):

                conversation.resume_chat(sid)

                st.session_state.pop("home_prompt", None)
                st.session_state.pop("voice_reply_" + mode, None)
                st.session_state.pop("browser_audio_" + mode, None)

                st.session_state["voice_epoch_" + mode] = (
                    st.session_state.get("voice_epoch_" + mode, 0) + 1
                )

                st.session_state.show_voice = False
                st.session_state.page = "Ask AIVA"

                st.rerun()

        current = next(
            (
                item for item in sessions
                if item["session_id"] == conversation.session_id
            ),
            None
        )

        if current:

            with st.expander("Manage current conversation"):

                sid = current["session_id"]

                name = st.text_input(
                    "Conversation name",
                    value=current["title"],
                    max_chars=80,
                    key="rename_title_" + mode + sid
                )

                if st.button(
                    "Save name",
                    key="rename_save_" + mode + sid
                ):

                    if has_permission(token, "view_" + mode):

                        try:
                            rename_session(sid, name, mode)
                            st.rerun()

                        except ValueError as error:
                            st.error(str(error))

                confirmed = st.checkbox(
                    "Confirm permanent deletion",
                    key="delete_confirm_" + mode + sid
                )

                if st.button(
                    "Delete conversation",
                    key="history_delete_" + mode + sid,
                    disabled=not confirmed
                ):

                    if has_permission(token, "view_" + mode):

                        delete_named_session(sid, mode)

                        conversation.new_chat()

                        st.session_state.pop(
                            "voice_reply_" + mode, None
                        )

                        st.session_state.pop(
                            "browser_audio_" + mode, None
                        )

                        st.session_state["voice_epoch_" + mode] = (
                            st.session_state.get(
                                "voice_epoch_" + mode, 0
                            ) + 1
                        )

                        st.session_state.show_voice = False

                        st.rerun()

        if not sessions:
            st.caption("Your conversations will appear here.")

# ==================================================
# DATA AND DISPLAY HELPERS
# ==================================================

def get_data(dataset):

    try:

        return load_data(dataset, mode)

    except Exception:

        st.warning(
            f"Unable to load {dataset} information."
        )

        return {}


def get_records(dataset, key):

    data = get_data(dataset)

    if isinstance(data, dict):

        records = data.get(key, [])

        if isinstance(records, list):

            return [
                item for item in records
                if isinstance(item, dict)
            ]

    return []


def money(value):
    return f"${value:,.2f}"


def pretty_date(value):

    try:

        return datetime.strptime(
            str(value),
            "%Y-%m-%d"
        ).strftime("%b %d, %Y")

    except (ValueError, TypeError):

        return str(value or "Not specified")


def pretty_time(value):

    try:

        return datetime.strptime(
            str(value),
            "%H:%M"
        ).strftime("%I:%M %p").lstrip("0")

    except (ValueError, TypeError):

        return str(value or "")


def heading(title, description):

    st.markdown(
        '<div class="aiva-eyebrow">YOUR WORKSPACE</div>',
        unsafe_allow_html=True
    )

    st.title(title)
    st.caption(description)
    st.write("")


def display_card(title, description):

    st.markdown(
        f"""
        <div class="aiva-card">
            <div class="aiva-card-title">
                {escape(str(title))}
            </div>
            <div class="aiva-card-detail">
                {escape(str(description))}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


def display_events(events):

    events = [
        event for event in events
        if not event.get("cancelled", False)
    ]


    if not events:

        st.info("No scheduled events found.")
        return

    events = sorted(
        events,
        key=lambda item: (
            str(item.get("date", "")),
            str(item.get("start", ""))
        )
    )

    rows = []

    for event in events:

        rows.append({
            "Event": event.get("title", ""),
            "Date": pretty_date(event.get("date")),
            "Starts": pretty_time(event.get("start")),
            "Ends": pretty_time(event.get("end")),
            "Priority": str(
                event.get("priority", "")
            ).title(),
            "Type": (
                "Flexible"
                if event.get("flexible")
                else "Fixed"
            ),
            "Recurrence": event.get("recurrence", "")
        })

    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        width="stretch"
    )


def display_tasks(tasks):

    if not tasks:

        st.info("No tasks found.")
        return

    for task in tasks:

        status = str(
            task.get("status", "pending")
        ).title()

        with st.container(border=True):

            left, right = st.columns([4, 1])

            with left:

                st.markdown(
                    "**" + str(task.get("title", "Task")) + "**"
                )

                st.caption(
                    "Due: "
                    + pretty_date(task.get("deadline"))
                    + " · "
                    + str(task.get("estimated_minutes", 0))
                    + " minutes"
                )

            with right:

                st.write(status)

                st.caption(
                    str(task.get("priority", "")).title()
                    + " priority"
                )


def display_nested(data):

    if isinstance(data, dict):

        for key, value in data.items():

            if key in {"id", "data_type"}:
                continue

            label = key.replace("_", " ").title()

            if isinstance(value, dict):

                with st.container(border=True):

                    st.subheader(label)
                    display_nested(value)

            elif isinstance(value, list):

                st.subheader(label)

                if not value:

                    st.caption("No records available.")

                else:

                    for item in value:

                        if isinstance(item, dict):

                            with st.container(border=True):

                                display_nested(item)

                        else:

                            st.write(str(item))

            else:

                st.write(f"**{label}:** {value}")

    elif isinstance(data, list):

        for item in data:

            with st.container(border=True):

                display_nested(item)

    else:

        st.write(data)


def finance_summary():

    data = get_data("finances")

    if not isinstance(data, dict):

        return None, None, []

    income = data.get(
        "monthly_income",
        data.get("income")
    )

    if isinstance(income, dict):
        income = income.get("amount")

    expenses = data.get("expenses", [])

    if not isinstance(expenses, list):

        return income, None, []

    valid = [
        item for item in expenses
        if isinstance(item, dict)
        and isinstance(
            item.get("amount"), (int, float)
        )
    ]

    total = (
        sum(item["amount"] for item in valid)
        if len(valid) == len(expenses)
        else None
    )

    return income, total, valid


# ==================================================
# AI RESPONSE HANDLING
# ==================================================

def ask_aiva(prompt):

    if not can_chat or conversation is None:

        st.error("Chat access is restricted.")
        return

    if not has_permission(token, "view_" + mode):

        st.error("Access denied.")
        return

    with st.chat_message("assistant"):

        with st.spinner("AIVA is thinking..."):

            try:

                result = conversation.chat(prompt, token=token)

            except Exception:

                st.error(
                    "AIVA could not complete this request. "
                    "Please check that Ollama is running."
                )

                return

        st.session_state["last_response_" + mode] = {
            "session_id": conversation.session_id,
            "result": result
        }

        st.markdown(result["answer"])

        with st.expander("Response information"):

            if result.get("pending_requests"):

                st.write(
                    "Pending approvals:",
                    result["pending_requests"]
                )


            st.write(
                "Tools:",
                result.get("tools_called", [])
            )

            st.write(
                "Sources:",
                result.get("sources", [])
            )

            st.write(
                "Memory:",
                result.get("memory_sources", [])
            )

            st.write(
                "Tokens:",
                result.get("usage", {}).get(
                    "total_tokens", 0
                )
            )

            st.write(
                "Response time:",
                result.get("elapsed_seconds", 0),
                "seconds"
            )


# ==================================================
# OVERVIEW
# ==================================================

if page == "Overview":

    render_home(
        role,
        mode,
        token,
        conversation,
        navigate,
        get_records
    )

elif page == "Legacy Overview":

    greeting = (
        "Hello, Diva."
        if is_owner and mode == "personal"
        else "Welcome to AIVA."
    )

    if role == "professor":
        greeting = "Welcome, Professor."

    st.markdown(
        f"""
        <div class="aiva-eyebrow">
            YOUR PERSONAL SPACE
        </div>

        <div class="aiva-hero">

            <div class="aiva-hero-title">
                {escape(greeting)}
            </div>

            <div class="aiva-hero-description">
                A beautiful day starts with a little clarity.
            </div>

        </div>
        """,
        unsafe_allow_html=True
    )

    if is_owner:

        st.subheader("What's on your mind?")

        with st.form("home_chat", clear_on_submit=True):

            prompt = st.text_input(
                "Ask AIVA",
                placeholder="How can I help you today?",
                label_visibility="collapsed"
            )

            submitted = st.form_submit_button(
                "Ask AIVA  →",
                type="primary",
                width="stretch"
            )

        if submitted and prompt.strip():

            st.session_state.home_prompt = prompt.strip()
            st.session_state.page = "Ask AIVA"
            st.rerun()

        a, b, c = st.columns(3)

        shortcuts = [
            (a, "Plan my day", "Help me plan my day."),
            (b, "Check my budget", "Summarize my monthly budget."),
            (c, "Organize my tasks", "Help me prioritize my pending tasks.")
        ]

        for column, label, question in shortcuts:

            if column.button(
                label,
                key="shortcut_" + label,
                width="stretch"
            ):

                st.session_state.home_prompt = question
                st.session_state.page = "Ask AIVA"
                st.rerun()

    st.write("")

    events = get_records("schedule", "events")
    tasks = get_records("tasks", "tasks")

    today = date.today().isoformat()

    upcoming = [
        event for event in events
        if str(event.get("date", "")) >= today
    ]

    academic = [
        event for event in upcoming
        if event.get("category") == "academic"
    ]

    pending_tasks = [
        task for task in tasks
        if task.get("status") != "completed"
    ]

    income, total, expenses = finance_summary()

    balance = (
        money(income - total)
        if isinstance(income, (int, float))
        and isinstance(total, (int, float))
        else "Unavailable"
    )

    st.subheader("Your life at a glance")

    a, b, c = st.columns(3)

    a.metric("Upcoming academic events", len(academic))
    b.metric("Pending tasks", len(pending_tasks))
    c.metric("Monthly balance", balance)

    st.write("")

    st.subheader("Coming up next")

    upcoming = sorted(
        upcoming,
        key=lambda item: (
            str(item.get("date", "")),
            str(item.get("start", ""))
        )
    )

    if upcoming:

        for event in upcoming[:4]:

            display_card(
                event.get("title", "Event"),
                pretty_date(event.get("date"))
                + " · "
                + pretty_time(event.get("start"))
                + " – "
                + pretty_time(event.get("end"))
            )

    else:

        st.caption("No upcoming dated events.")

    st.write("")
    st.subheader("Explore your workspace")

    links = [
        ("Academic Planner", "Exams, assignments and study plans"),
        ("Work Planner", "Shifts and work commitments"),
        ("Daily Planner", "Your schedule and daily tasks"),
        ("My Finances", "Income, expenses and savings"),
        ("Travel Planner", "Trips and travel preparations"),
        ("Wellness", "Fitness and personal routines")
    ]

    columns = st.columns(3)

    for index, (name, description) in enumerate(links):

        with columns[index % 3]:

            with st.container(border=True):

                st.markdown("**" + name + "**")
                st.caption(description)

                st.button(
                    "Open workspace →",
                    key="home_" + name,
                    width="stretch",
                    on_click=navigate,
                    args=(name,)
                )

    if mode == "demo":

        with st.expander("Project development information"):

            a, b = st.columns(2)

            a.metric("Previous automated tests", "34/34")
            b.metric("Previous knowledge chunks", "56")

            st.caption(
                "Historical development results, "
                "not a live test run."
            )


# ==================================================
# AI CHAT
# ==================================================

elif page == "Ask AIVA":

    heading(
        "Ask AIVA",
        "Your wish is my command."
    )

    if not can_chat:

        st.info(
            "Interactive chat requires Personal "
            "or Professor access."
        )

    else:



        saved_chats = named_sessions(mode)

        left, right = st.columns([3, 1])

        with left:

            st.caption(
                f"{len(saved_chats)} saved conversations"
            )

        with right:

            if st.button(
                "New chat",
                key="main_new_chat",
                width="stretch"
            ):

                conversation.new_chat()

                st.session_state.pop(
                    "last_response_" + mode, None
                )

                st.session_state.pop(
                    "home_prompt", None
                )

                st.session_state.show_voice = False

                st.rerun()

        with st.expander(
            "Past conversations",
            expanded=True
        ):

            if not saved_chats:

                st.caption(
                    "No saved conversations yet."
                )

            for item in saved_chats:

                sid = item["session_id"]

                title = item["title"]

                if sid == conversation.session_id:
                    title += " (Current)"

                a, b = st.columns([4, 1])

                a.write(title)

                a.caption(
                    str(item["message_count"])
                    + " saved messages"
                )

                if b.button(
                    "Open",
                    key="main_history_" + mode + sid
                ):

                    conversation.resume_chat(sid)

                    st.session_state.pop(
                        "home_prompt", None
                    )

                    st.session_state.pop(
                        "voice_reply_" + mode, None
                    )

                    st.session_state.pop(
                        "browser_audio_" + mode, None
                    )

                    st.session_state.show_voice = False

                    st.rerun()


        current_title = next(
            (
                item["title"]
                for item in named_sessions(mode)
                if item["session_id"] == conversation.session_id
            ),
            "New conversation"
        )

        st.subheader(current_title)

        for message in conversation.history():

            with st.chat_message(message["role"]):

                st.markdown(message["content"])

        latest = st.session_state.get(
            "last_response_" + mode
        )

        if (
            latest
            and latest["session_id"] == conversation.session_id
        ):

            details = latest["result"]

            with st.expander("Response information"):

                st.write(
                    "Tools:",
                    details.get("tools_called", [])
                )

                st.write(
                    "Sources:",
                    details.get("sources", [])
                )

                st.write(
                    "Execution:",
                    details.get("execution_path", "")
                )

                st.write(
                    "Pending approvals:",
                    details.get("pending_requests", [])
                )

                st.write(
                    "Response time:",
                    details.get("elapsed_seconds", 0),
                    "seconds"
                )

        prompt = st.chat_input(
            "Ask AIVA anything..."
        )

        home_prompt = st.session_state.pop(
            "home_prompt", None
        )

        prompt = prompt or home_prompt

        if prompt:

            with st.chat_message("user"):

                st.write(prompt)

            ask_aiva(prompt)

            st.rerun()



# ==================================================
# ACADEMIC PLANNER
# ==================================================

elif page == "Academic Planner":

    heading(
        "Academic Planner",
        "Your goals, deadlines and academic journey."
    )

    events = [
        event
        for event in get_records("schedule", "events")
        if event.get("category") == "academic"
    ]

    tasks = [
        task
        for task in get_records("tasks", "tasks")
        if task.get("category") == "academic"
    ]

    a, b, c = st.columns(3)

    a.metric("Academic events", len(events))
    b.metric("Assignments", len(tasks))

    c.metric(
        "Pending assignments",
        sum(
            task.get("status") != "completed"
            for task in tasks
        )
    )

    st.write("")
    st.subheader("Exams and study sessions")

    display_events(events)

    st.write("")
    st.subheader("Assignments and tasks")

    display_tasks(tasks)


# ==================================================
# WORK PLANNER
# ==================================================

elif page == "Work Planner":

    heading(
        "Work Planner",
        "Find balance between work and everything else."
    )

    events = [
        event
        for event in get_records("schedule", "events")
        if event.get("category") == "work"
    ]

    st.metric("Scheduled work events", len(events))

    st.write("")
    st.subheader("Your work schedule")

    display_events(events)

    if can_chat:

        st.button(
            "Discuss my work schedule with AIVA",
            on_click=navigate,
            args=("Ask AIVA",),
            width="stretch"
        )


# ==================================================
# DAILY PLANNER
# ==================================================

elif page == "Daily Planner":

    heading(
        "Daily Planner",
        "Make time for what matters."
    )

    events = get_records("schedule", "events")
    tasks = get_records("tasks", "tasks")

    a, b = st.columns(2)

    a.metric("Scheduled events", len(events))

    b.metric(
        "Pending tasks",
        sum(
            task.get("status") != "completed"
            for task in tasks
        )
    )

    schedule_tab, task_tab = st.tabs([
        "My Schedule",
        "My Tasks"
    ])

    with schedule_tab:

        selected_date = st.date_input(
            "Choose a date",
            value=date.today()
        )

        matching = get_schedule(
            selected_date.isoformat(),
            mode
        )["events"]

        display_events(matching)

        with st.expander("View all scheduled events"):

            display_events(events)

    with task_tab:

        task_filter = st.selectbox(
            "Filter tasks",
            ["All tasks", "Pending", "Completed"]
        )

        filtered = tasks

        if task_filter != "All tasks":

            filtered = [
                task for task in tasks
                if str(task.get("status", "")).lower()
                == task_filter.lower()
            ]

        display_tasks(filtered)


# ==================================================
# FINANCES
# ==================================================

elif page == "My Finances":

    heading(
        "My Finances",
        "Spend thoughtfully. Save intentionally."
    )

    income, total, expenses = finance_summary()

    if (
        isinstance(income, (int, float))
        and isinstance(total, (int, float))
    ):

        a, b, c = st.columns(3)

        a.metric("Monthly income", money(income))
        b.metric("Total expenses", money(total))
        c.metric("Remaining balance", money(income - total))

        if income > 0:

            usage = total / income

            st.write("")
            st.subheader("Budget utilization")

            st.progress(
                max(0.0, min(usage, 1.0)),
                text=f"{usage * 100:.1f}% of income allocated"
            )

            if total > income:

                st.warning(
                    "Expenses exceed your monthly income."
                )

    else:

        st.warning(
            "Financial totals could not be calculated "
            "from the available records."
        )

    st.write("")

    if expenses:

        df = pd.DataFrame(expenses)

        if {"category", "amount"}.issubset(df.columns):

            chart_col, table_col = st.columns([1.2, 1])

            with chart_col:

                st.subheader("Where your money goes")

                chart_data = (
                    df.groupby("category", as_index=False)
                    ["amount"].sum()
                )

                st.bar_chart(
                    chart_data,
                    x="category",
                    y="amount",
                    color="#D5A3B2",
                    horizontal=True
                )

            with table_col:

                st.subheader("Expense breakdown")

                st.dataframe(
                    df[["category", "amount"]],
                    hide_index=True,
                    width="stretch",
                    column_config={
                        "category": "Category",
                        "amount": st.column_config.NumberColumn(
                            "Amount",
                            format="$%.2f"
                        )
                    }
                )

        else:

            display_nested(expenses)

    with st.expander("Financial information"):

        display_nested(get_data("finances"))


# ==================================================
# TRAVEL PLANNER
# ==================================================

elif page == "Travel Planner":

    heading(
        "Travel Planner",
        "Collect memories, not just destinations."
    )

    travel = get_data("travel")

    if travel:

        display_nested(travel)

    else:

        st.info("No travel plans available.")


# ==================================================
# WELLNESS
# ==================================================

elif page == "Wellness":

    heading(
        "Wellness",
        "Taking care of yourself is a priority."
    )

    wellness = get_data("wellness")

    if wellness:

        display_nested(wellness)

    else:

        st.info("No wellness records available.")


# ==================================================
# MEMORY MANAGEMENT
# ==================================================

elif page == "Knows Me":

    if (
        not can_chat
        or conversation is None
        or not has_permission(token, memory_permission)
    ):

        st.error("Access denied.")
        st.stop()

    heading(
        "AIVA Knows Me",
        "The little things that make you, you."
    )

    memories = conversation.memories()

    st.metric("Saved memories", len(memories))

    st.write("")

    for item in memories:

        with st.container(border=True):

            st.caption(
                str(item["category"]).upper()
            )

            st.write(item["content"])

            st.caption(item["source"])

            if st.button(
                "Delete memory",
                key="delete_" + item["id"]
            ):

                if has_permission(token, memory_permission):

                    delete_memory(item["id"], mode)
                    st.rerun()

                else:

                    st.error("Access denied.")

    st.subheader("Something new to remember")

    with st.form("memory_form", clear_on_submit=True):

        category = st.selectbox(
            "Category",
            [
                "preference",
                "academic",
                "work",
                "lifestyle",
                "travel",
                "communication",
                "goal"
            ]
        )

        content = st.text_area(
            "What should AIVA remember?",
            max_chars=1000
        )

        approved = st.checkbox(
            "I approve saving this memory."
        )

        submitted = st.form_submit_button(
            "Save memory",
            type="primary"
        )

        if submitted:

            if not has_permission(token, memory_permission):

                st.error("Access denied.")

            elif approved and content.strip():

                try:

                    save_approved_memory(
                        category,
                        content,
                        mode
                    )

                    st.success("Memory saved successfully.")

                except ValueError as error:

                    st.error(str(error))

            else:

                st.warning(
                    "Enter a memory and confirm approval."
                )


# ==================================================
# APPROVAL CENTER
# ==================================================

elif page == "Approval Center":

    render_approval_center(token, mode)

elif page == "Legacy Approval Center":

    if not is_owner:

        st.error("Access denied.")
        st.stop()

    heading(
        "Approval Center",
        "Your wish. Your permission. Your control."
    )

    history = get_approval_history(mode)

    pending = [
        item for item in history
        if item.get("status") == "pending"
    ]

    a, b, c = st.columns(3)

    a.metric("Pending requests", len(pending))

    b.metric(
        "Approved",
        sum(
            item.get("status") == "approved"
            for item in history
        )
    )

    c.metric("Total requests", len(history))

    st.write("")
    st.subheader("Request history")

    if history:

        for item in history:

            with st.container(border=True):

                action = str(
                    item.get("action", "Request")
                ).replace("_", " ").title()

                st.markdown("**" + action + "**")

                st.caption(
                    str(item.get("status", "")).upper()
                )

                st.caption(
                    "Request: " + str(item.get("id", ""))
                )

                parameters = item.get("parameters", {})

                if isinstance(parameters, str):

                    try:

                        parameters = json.loads(parameters)

                    except (ValueError, TypeError):

                        pass

                with st.expander("Request details"):

                    display_nested(parameters)

                    st.write(
                        "Created:",
                        item.get("created_at", "")
                    )

                    st.write(
                        "Expires:",
                        item.get("expires_at", "")
                    )

    else:

        st.info("No approval requests found.")

    st.caption(
        "Approval execution controls will be connected "
        "after additional validation testing."
    )


# ==================================================
# SETTINGS
# ==================================================

elif page == "Settings":

    if not is_owner:

        st.error("Access denied.")
        st.stop()

    heading(
        "Settings",
        "Your assistant, your preferences."
    )

    appearance, accounts_tab, privacy = st.tabs([
        "Appearance",
        "Access Management",
        "Privacy"
    ])

    with appearance:

        st.subheader("Ivory & Blush Edition")

        st.caption(
            "A soft luxury aesthetic designed for AIVA."
        )

        st.markdown("""
            <div style="
                display:flex;
                gap:12px;
                flex-wrap:wrap;
                margin:20px 0;
            ">

                <div style="
                    background:#FFFCF7;
                    width:75px;
                    height:75px;
                    border:1px solid #E6BFC9;
                    border-radius:14px;">
                </div>

                <div style="
                    background:#F5E1E5;
                    width:75px;
                    height:75px;
                    border-radius:14px;">
                </div>

                <div style="
                    background:#E6BFC9;
                    width:75px;
                    height:75px;
                    border-radius:14px;">
                </div>

                <div style="
                    background:#B47C90;
                    width:75px;
                    height:75px;
                    border-radius:14px;">
                </div>

                <div style="
                    background:#523D44;
                    width:75px;
                    height:75px;
                    border-radius:14px;">
                </div>

            </div>
        """, unsafe_allow_html=True)

        st.write("Current theme: Ivory & Blush")

    with accounts_tab:

        if has_permission(token, "manage_access"):

            st.subheader("Account management")

            accounts = list_accounts(token)

            st.dataframe(
                accounts,
                width="stretch",
                hide_index=True
            )

            st.subheader("Professor access")

            with st.form(
                "professor_access_form",
                clear_on_submit=True
            ):

                password = st.text_input(
                    "New professor password",
                    type="password"
                )

                valid_days = st.number_input(
                    "Access validity in days",
                    min_value=1,
                    max_value=30,
                    value=15
                )

                submitted = st.form_submit_button(
                    "Create or renew access",
                    type="primary"
                )

                if submitted:

                    try:

                        result = create_professor_access(
                            token,
                            password,
                            int(valid_days)
                        )

                        st.success(
                            "Professor access configured."
                        )

                        st.write(
                            "Expires:",
                            result["expires_at"]
                        )

                    except (
                        ValueError,
                        PermissionError
                    ) as error:

                        st.error(str(error))

            st.divider()

            confirm = st.checkbox(
                "Confirm revoking professor access"
            )

            if st.button("Revoke professor access"):

                if confirm:

                    result = revoke_professor_access(token)

                    st.success(result["status"])

                else:

                    st.warning(
                        "Please confirm revocation first."
                    )

    with privacy:

        st.subheader("Your privacy matters")

        st.write(
            "Personal, Professor and Demo records are stored separately."
        )

        st.write(
            "Passwords are stored as salted password hashes."
        )

        st.write(
            "AIVA uses a locally running language model."
        )

        st.caption(
            "Local database encryption and additional "
            "security testing are still pending."
        )


# ==================================================
# FOOTER
# ==================================================

st.markdown("""
    <div class="aiva-footer">
        AIVA · IVORY & BLUSH EDITION
        <br><br>
        Be the DIVA, leave the rest to AIVA.
    </div>
""", unsafe_allow_html=True)
