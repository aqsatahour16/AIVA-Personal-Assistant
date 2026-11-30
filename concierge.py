from datetime import date
from html import escape

import streamlit as st

from auth import has_permission
from voice import listen, synthesize_audio, get_greeting


# ==================================================
# LUXURY CONCIERGE STYLE
# ==================================================

def concierge_style():

    st.html("""
<style>

.concierge-brand {
    font-family: Georgia, serif;
    font-size: 42px;
    letter-spacing: 12px;
    color: #714B56;
    text-align: center;
}

.concierge-greeting {
    font-family: Georgia, serif;
    font-size: 36px;
    color: #523D44;
    text-align: center;
    margin: 15px 0;
}

.concierge-description {
    color: #96717C;
    text-align: center;
    font-size: 16px;
    line-height: 1.8;
    max-width: 650px;
    margin: auto;
}

.concierge-orb {
    height: 150px;
    width: 150px;
    border-radius: 50%;
    position: relative;
    margin: 35px auto;
    background: radial-gradient(
        circle at 28% 22%,
        #FFFFFF 0%,
        #F8DFE8 25%,
        #E6B9CB 50%,
        #C68EA5 80%,
        #DAB0C1 100%
    );
    box-shadow:
        0 0 40px #EAC7D5,
        0 0 75px #F5E1E5,
        inset -8px -10px 25px #C58DA4;
    animation: float-orb 4s ease-in-out infinite;
}

.concierge-orb::before {
    content: "";
    position: absolute;
    width: 190px;
    height: 65px;
    border: 1px solid #D8ABBC;
    border-radius: 50%;
    top: 43px;
    left: -20px;
    transform: rotate(-25deg);
}

.concierge-orb::after {
    content: "✦";
    position: absolute;
    font-size: 55px;
    color: #FFFFFF;
    top: 35px;
    left: 49px;
}

@keyframes float-orb {
    0%, 100% {
        transform: translateY(0);
    }
    50% {
        transform: translateY(-9px);
    }
}

.concierge-orb.thinking {
    animation: pulse-orb 1s infinite;
}

.concierge-orb.speaking {
    animation: pulse-orb 0.65s infinite;
}

@keyframes pulse-orb {
    0%, 100% {
        transform: scale(1);
    }
    50% {
        transform: scale(1.07);
    }
}

.concierge-agenda {
    background: #FFFFFF;
    border: 1px solid #EDDFE2;
    border-left: 4px solid #B47C90;
    border-radius: 14px;
    padding: 16px;
    margin-bottom: 10px;
}

.agenda-title {
    color: #523D44;
    font-weight: 600;
    font-size: 16px;
}

.agenda-time {
    color: #96717C;
    font-size: 13px;
    margin-top: 5px;
}

[data-testid="stSidebar"] button {
    min-height: 34px;
    padding: 5px 12px;
    justify-content: flex-start !important;
}

[data-testid="stSidebar"] button p {
    text-align: left !important;
}

[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
    gap: 0.4rem;
}

button[kind="primary"] p {
    color: #FFFFFF !important;
}

@media (prefers-reduced-motion: reduce) {

    .concierge-orb {
        animation: none !important;
    }

}

</style>
""")


# ==================================================
# ANIMATED ORB
# ==================================================

def show_orb(container, state="idle"):

    allowed_states = {
        "idle",
        "thinking",
        "speaking"
    }

    if state not in allowed_states:
        state = "idle"

    container.html(
        f'<div class="concierge-orb {state}"></div>'
    )


# ==================================================
# MODE-SPECIFIC PERSONALITY
# ==================================================

def homepage_identity(role):

    if role == "owner":

        return (
            "At your service, Diva.",
            "Leave the little things to me."
        )

    if role == "professor":

        return (
            "Hello, Professor!",
            "I'm AIVA, Aqsa's personal AI agent. "
            "How may I assist you today?"
        )

    return (
        "Hello, I'm AIVA.",
        "Aqsa's personal AI assistant. "
        "Come experience what I can do."
    )


# ==================================================
# VOICE INTERACTION
# ==================================================



def voice_interaction(
    role,
    mode,
    token,
    conversation,
    orb
):

    import hashlib

    if (
        role not in {"owner", "professor"}
        or conversation is None
        or conversation.mode != mode
        or (role == "professor" and mode != "professor")
        or not has_permission(token, "view_" + mode)
    ):
        st.error("Voice access denied.")
        return

    st.subheader("Talk to AIVA")

    audio_key = "browser_audio_" + mode
    mute_key = "voice_muted_" + mode
    reply_key = "voice_reply_" + mode
    processed_key = "processed_voice_" + mode
    epoch_key = "voice_epoch_" + mode

    st.session_state.setdefault(mute_key, False)
    st.session_state.setdefault(epoch_key, 0)

    def stop_audio():
        st.session_state.pop(audio_key, None)

    def toggle_mute():

        st.session_state[mute_key] = not (
            st.session_state[mute_key]
        )

        stop_audio()

    def end_voice():

        stop_audio()

        st.session_state.pop(reply_key, None)
        st.session_state.pop(processed_key, None)

        st.session_state[epoch_key] += 1
        st.session_state.show_voice = False

        st.session_state.pop(
            "welcome_audio_" + mode, None
        )

        st.session_state.pop(
            "last_response_" + mode, None
        )

        st.session_state.pop(
            "home_prompt", None
        )

        # Messages have already been saved to SQLite.
        # End this session without deleting its history.

        conversation.new_chat()

        st.session_state.page = "Ask AIVA"

    a, b, c = st.columns(3)

    a.button(
        "Stop speaking",
        key="stop_voice_" + mode,
        on_click=stop_audio,
        width="stretch"
    )

    b.button(
        "Unmute" if st.session_state[mute_key] else "Mute",
        key="mute_voice_" + mode,
        on_click=toggle_mute,
        width="stretch"
    )

    c.button(
        "End conversation",
        key="end_voice_" + mode,
        on_click=end_voice,
        width="stretch"
    )

    if st.session_state[mute_key]:
        st.caption("Muted. Written replies only.")
    else:
        st.caption("Speak naturally. I'll answer when you're done.")

    player = st.empty()

    fresh_audio = False

    recording = st.audio_input(
        "Tap to speak",
        key=(
            "voice_recording_"
            + mode
            + str(st.session_state[epoch_key])
        )
    )

    if recording is not None:

        audio = recording.getvalue()

        recording_id = hashlib.sha256(audio).hexdigest()

        if st.session_state.get(processed_key) != recording_id:

            st.session_state[processed_key] = recording_id

            stop_audio()

            try:

                show_orb(orb, "thinking")

                with st.spinner("Listening..."):

                    text = listen(audio)

                if not text.strip():

                    st.warning("I didn't catch that. Try again.")
                    return

                if not has_permission(token, "view_" + mode):

                    st.error("Access denied.")
                    return

                with st.spinner("Thinking..."):

                    result = conversation.chat(text, token=token)

                if not has_permission(token, "view_" + mode):
                    return

                answer = result["answer"]

                st.session_state[reply_key] = {
                    "question": text,
                    "answer": answer,
                    "sources": result.get("sources", []),
                    "tools": result.get("tools_called", []),
                    "memory": result.get("memory_sources", [])
                }

                if not st.session_state[mute_key]:

                    try:

                        st.session_state[audio_key] = (
                            synthesize_audio(answer)
                        )

                        fresh_audio = True

                    except Exception:

                        st.warning(
                            "Voice unavailable. Your answer is ready."
                        )

            except Exception as error:

                st.error(
                    "Voice processing failed: "
                    + type(error).__name__
                )

            finally:

                show_orb(orb, "idle")

    transcript = conversation.history()

    if transcript:

        with st.expander(
            "Current conversation transcript"
        ):

            for message in transcript:

                with st.chat_message(message["role"]):

                    st.markdown(message["content"])

        st.caption(
            "This conversation is saved automatically."
        )

    saved = st.session_state.get(reply_key)

    if saved:

        with st.container(border=True):

            st.caption("YOU")
            st.write(saved["question"])

            st.caption("AIVA")
            st.markdown(saved["answer"])

            with st.expander("Response information"):

                st.write("Sources:", saved["sources"])
                st.write("Tools:", saved["tools"])
                st.write("Memory:", saved["memory"])

        if not st.session_state[mute_key]:

            if st.button(
                "Play answer again",
                key="replay_voice_" + mode
            ):

                try:

                    if not st.session_state.get(audio_key):

                        st.session_state[audio_key] = (
                            synthesize_audio(saved["answer"])
                        )

                    fresh_audio = True

                except Exception:

                    st.warning("Playback unavailable.")

    if (
        not st.session_state[mute_key]
        and st.session_state.get(audio_key)
        and has_permission(token, "view_" + mode)
    ):

        player.audio(
            st.session_state[audio_key],
            format="audio/wav",
            autoplay=fresh_audio
        )


# ==================================================
# CALENDAR AND DAILY AGENDA
# ==================================================

def daily_agenda(events):

    st.subheader("Your daily agenda")

    selected_date = st.date_input(
        "Choose a day",
        value=date.today(),
        key="concierge_calendar"
    )

    target = selected_date.isoformat()

    matching = []

    for event in events:

        if event.get("cancelled", False):
            continue

        if target in event.get("excluded_dates", []):
            continue


        event_date = str(
            event.get("date", "")
        )

        recurrence = event.get("recurrence")

        if (
            event_date == target
            or (
                recurrence == "daily"
                and event_date
                and event_date <= target
            )
        ):

            matching.append(event)

    matching.sort(
        key=lambda item: str(
            item.get("start", "")
        )
    )

    if not matching:

        st.info(
            "Nothing scheduled for this day."
        )

    for event in matching:

        title = escape(
            str(event.get("title", "Event"))
        )

        start = escape(
            str(event.get("start", ""))
        )

        end = escape(
            str(event.get("end", ""))
        )

        category = escape(
            str(event.get("category", "")).title()
        )

        st.html(
            f"""
<div class="concierge-agenda">
<div class="agenda-title">{title}</div>
<div class="agenda-time">
{start} – {end} · {category}
</div>
</div>
"""
        )


# ==================================================
# UPCOMING EVENTS
# ==================================================

def upcoming_events(events):

    st.subheader("Coming up next")

    today = date.today().isoformat()

    upcoming = [
        event for event in events
        if str(event.get("date", "")) >= today
        and not event.get("cancelled", False)
        and event.get("date") not in event.get(
            "excluded_dates", []
        )
    ]

    upcoming.sort(
        key=lambda item: (
            str(item.get("date", "")),
            str(item.get("start", ""))
        )
    )

    if not upcoming:

        st.caption("No upcoming dated events.")
        return

    for event in upcoming[:5]:

        title = escape(
            str(event.get("title", "Event"))
        )

        event_date = escape(
            str(event.get("date", ""))
        )

        start = escape(
            str(event.get("start", ""))
        )

        st.html(
            f"""
<div class="concierge-agenda">
<div class="agenda-title">{title}</div>
<div class="agenda-time">
{event_date} · {start}
</div>
</div>
"""
        )


# ==================================================
# WORKSPACE SHORTCUTS
# ==================================================

def workspace_shortcuts(navigate):

    st.subheader("Explore your workspace")

    destinations = [
        ("Academics", "Academic Planner"),
        ("Work", "Work Planner"),
        ("My Day", "Daily Planner"),
        ("Finances", "My Finances"),
        ("Travel", "Travel Planner"),
        ("Wellness", "Wellness")
    ]

    columns = st.columns(3)

    for index, (label, page) in enumerate(
        destinations
    ):

        with columns[index % 3]:

            st.button(
                label,
                key="concierge_nav_" + page,
                width="stretch",
                on_click=navigate,
                args=(page,)
            )


# ==================================================
# PERSONAL, PROFESSOR AND DEMO HOMEPAGES
# ==================================================



def spoken_welcome(role, mode):

    from datetime import datetime

    hour = datetime.now().hour

    if hour < 12:
        greeting = "Good morning"

    elif hour < 17:
        greeting = "Good afternoon"

    else:
        greeting = "Good evening"

    if role == "professor":

        return (
            greeting + ", Professor! Welcome to AIVA, "
            "your artificial intelligence virtual assistant. "
            "I bring intelligent planning, personalized memory, "
            "and responsible automation together. "
            "Let's explore what I can do!"
        )

    if mode == "personal":

        return (
            greeting + ", Diva! Welcome back. "
            "I'm AIVA, your personal assistant. "
            "From your busy schedules to your little adventures, "
            "I've got you covered. "
            "Be the Diva, leave the rest to AIVA!"
        )

    return (
        greeting + "! Welcome to AIVA. "
        "Your intelligent personal assistant. "
        "Your wish is my command!"
    )


def render_spoken_welcome(role, mode, token, orb):

    mute_key = "voice_muted_" + mode

    st.session_state.setdefault(mute_key, False)

    greeting_key = "welcome_seen"
    audio_key = "welcome_audio_" + mode

    fresh = False

    if st.session_state.get(greeting_key) != token:

        st.session_state[greeting_key] = token

        if not st.session_state[mute_key]:

            try:

                show_orb(orb, "thinking")

                st.session_state[audio_key] = synthesize_audio(
                    spoken_welcome(role, mode)
                )

                fresh = True

            except Exception:
                st.caption("Welcome voice is currently unavailable.")

            finally:
                show_orb(orb, "idle")

    a, b, c = st.columns(3)

    if a.button(
        "Replay welcome",
        key="welcome_replay_" + mode,
        disabled=st.session_state[mute_key],
        width="stretch"
    ):

        try:

            st.session_state[audio_key] = synthesize_audio(
                spoken_welcome(role, mode)
            )

            fresh = True

        except Exception:
            st.warning("Welcome playback unavailable.")

    if b.button(
        "Stop",
        key="welcome_stop_" + mode,
        width="stretch"
    ):

        st.session_state.pop(audio_key, None)
        st.rerun()

    if c.button(
        "Unmute" if st.session_state[mute_key] else "Mute",
        key="welcome_mute_" + mode,
        width="stretch"
    ):

        st.session_state[mute_key] = not st.session_state[mute_key]

        st.session_state.pop(audio_key, None)
        st.session_state.pop("browser_audio_" + mode, None)

        st.rerun()

    if (
        st.session_state.get(audio_key)
        and not st.session_state[mute_key]
        and has_permission(token, "view_" + mode)
    ):

        st.audio(
            st.session_state[audio_key],
            format="audio/wav",
            autoplay=fresh
        )



def render_home(
    role,
    mode,
    token,
    conversation,
    navigate,
    get_records
):

    concierge_style()

    title, description = homepage_identity(role)

    st.html(
        '<div class="concierge-brand">AIVA.</div>'
    )

    orb = st.empty()

    show_orb(orb)

    st.html(
        f"""
<div class="concierge-greeting">
{escape(title)}
</div>
<div class="concierge-description">
{escape(description)}
</div>
"""
    )

    st.write("")


    if role in {"owner", "professor"}:

        if role == "professor":
            st.info("Independent fictional Professor workspace.")

        left, center, right = st.columns([1, 2, 1])

        with center:

            if st.button(
                "Speak to AIVA",
                type="primary",
                width="stretch"
            ):

                st.session_state.pop(
                    "welcome_audio_" + mode, None
                )

                if not st.session_state.get(
                    "show_voice", False
                ):

                    conversation.new_chat()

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

                st.session_state.show_voice = True

            st.button(
                "I'd rather type",
                width="stretch",
                on_click=navigate,
                args=("Ask AIVA",)
            )


            if not st.session_state.get("show_voice", False):

                render_spoken_welcome(
                    role, mode, token, orb
                )

        if st.session_state.get("show_voice", False):

            voice_interaction(
                role,
                mode,
                token,
                conversation,
                orb
            )

    else:

        st.caption("AIVA demonstration experience.")

        if st.button("Meet AIVA"):

            try:

                st.audio(
                    synthesize_audio(get_greeting("demo")),
                    format="audio/wav",
                    autoplay=True
                )

            except Exception:

                st.warning("Voice playback unavailable.")

    st.divider()

    events = get_records(
        "schedule",
        "events"
    )

    if role == "owner":

        st.subheader("Your daily edit")

    elif role == "professor":

        st.subheader("Experience my planning tools")

    else:

        st.subheader("Discover intelligent planning")

    left, right = st.columns(2)

    with left:

        daily_agenda(events)

    with right:

        upcoming_events(events)

    st.divider()

    workspace_shortcuts(navigate)

    