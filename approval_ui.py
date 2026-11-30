import json
import streamlit as st

from auth import validate_session, has_permission

from hitl import (
    list_pending,
    get_history,
    approve_request,
    deny_request
)


# ==================================================
# ACCESS CONTROL
# ==================================================

def can_manage_approvals(token, mode):

    if mode not in {"personal", "demo", "professor"}:
        return False

    session = validate_session(token) if token else None

    if not session:
        return False

    role = session.get("role")

    allowed_workspace = (
        (role == "owner" and mode in {"personal", "demo"})
        or
        (role == "professor" and mode == "professor")
    )

    return (
        allowed_workspace
        and has_permission(token, "view_" + mode)
        and has_permission(token, "approve_" + mode)
    )


# ==================================================
# FRIENDLY ACTION NAMES
# ==================================================

ACTION_NAMES = {
    "create_event": "Create a calendar event",
    "create_task": "Create a task",
    "add_expense": "Record additional spending",

    "cancel_event": "Cancel one event occurrence",
    "restore_event": "Restore an event occurrence",
    "reschedule_event": "Reschedule an event",
    "complete_task": "Complete a task",
    "update_expense": "Update an expense",
    "mark_item_packed": "Mark travel item as packed",
    "send_message_simulated": "Simulate sending a message"
}


def show_parameters(parameters):

    if isinstance(parameters, str):

        try:
            parameters = json.loads(parameters)

        except ValueError:
            st.write(parameters)
            return

    if isinstance(parameters, dict):

        for key, value in parameters.items():

            label = key.replace("_", " ").title()

            st.text(f"{label}: {value}")

    else:
        st.write(parameters)


# ==================================================
# APPROVAL EXECUTION
# ==================================================

def resolve_request(token, mode, request_id, approved):

    if not can_manage_approvals(token, mode):

        st.error("You do not have approval permission.")
        return

    try:

        if approved:

            result = approve_request(
                request_id,
                mode
            )

        else:

            result = deny_request(
                request_id,
                mode
            )

        st.session_state.approval_notice = {
            "mode": mode,
            "result": result
        }

        st.rerun()

    except Exception:

        st.error(
            "The request could not be processed safely."
        )


# ==================================================
# APPROVAL RESULT
# ==================================================

def show_notice(mode):

    notice = st.session_state.pop(
        "approval_notice",
        None
    )

    if not notice or notice.get("mode") != mode:
        return

    result = notice["result"]
    status = result.get("status")

    if status == "executed":

        st.success(
            result.get(
                "message",
                "Action completed successfully."
            )
        )

    elif status == "denied":

        st.info(
            "Request rejected. No records were changed."
        )

    else:

        st.warning(
            result.get(
                "message",
                "The request is no longer available."
            )
        )


# ==================================================
# PENDING REQUEST CARD
# ==================================================

def request_card(item, token, mode):

    request_id = item["id"]

    action = ACTION_NAMES.get(
        item["action"],
        item["action"].replace("_", " ").title()
    )

    with st.container(border=True):

        st.subheader(action)

        st.caption("AWAITING YOUR PERMISSION")

        st.write(
            "AIVA has proposed the following change."
        )

        show_parameters(
            item.get("parameters", {})
        )

        st.caption(
            "Request ID: " + request_id
        )

        st.caption(
            "Expires: " + item.get("expires_at", "")
        )

        confirmed = st.checkbox(
            "I have reviewed this proposed action.",
            key=f"confirm_{mode}_{request_id}"
        )

        left, right = st.columns(2)

        with left:

            if st.button(
                "Approve",
                key=f"approve_{mode}_{request_id}",
                type="primary",
                width="stretch",
                disabled=not confirmed
            ):

                resolve_request(
                    token,
                    mode,
                    request_id,
                    True
                )

        with right:

            if st.button(
                "Reject",
                key=f"reject_{mode}_{request_id}",
                width="stretch"
            ):

                resolve_request(
                    token,
                    mode,
                    request_id,
                    False
                )


# ==================================================
# APPROVAL HISTORY
# ==================================================

def history_card(item):

    action = ACTION_NAMES.get(
        item["action"],
        item["action"].replace("_", " ").title()
    )

    status = item.get("status", "unknown")

    labels = {
        "pending": "Awaiting approval",
        "executed": "Completed",
        "denied": "Rejected",
        "expired": "Expired",
        "failed": "Failed",
        "executing": "Processing"
    }

    with st.container(border=True):

        left, right = st.columns([3, 1])

        with left:

            st.markdown("**" + action + "**")
            st.caption(item.get("created_at", ""))

        with right:

            if status == "executed":

                st.success("Completed")

            elif status == "failed":

                st.error("Failed")

            else:

                st.caption(
                    labels.get(status, status.title())
                )

        with st.expander("View request details"):

            st.caption(item["id"])

            show_parameters(
                item.get("parameters", {})
            )

            if item.get("result"):

                show_parameters(item["result"])


# ==================================================
# MAIN APPROVAL CENTER
# ==================================================

def render_approval_center(token, mode):

    st.title("Approval Center")

    st.caption(
        "Your wish. Your permission. Your control."
    )

    if not can_manage_approvals(token, mode):

        st.error(
            "Approval access is restricted."
        )

        return

    st.info(
        "AIVA can suggest changes, but you remain "
        "in control of their execution."
    )

    show_notice(mode)

    try:

        pending = list_pending(mode)
        history = get_history(mode)

    except Exception:

        st.error(
            "Unable to retrieve approval records."
        )

        return

    completed = sum(
        item.get("status") == "executed"
        for item in history
    )

    rejected = sum(
        item.get("status") == "denied"
        for item in history
    )

    a, b, c = st.columns(3)

    a.metric("Awaiting approval", len(pending))
    b.metric("Completed", completed)
    c.metric("Rejected", rejected)

    st.write("")

    pending_tab, history_tab = st.tabs([
        "Awaiting your decision",
        "Request history"
    ])

    with pending_tab:

        if not pending:

            st.success(
                "You're all caught up! "
                "No requests are awaiting approval."
            )

        else:

            for item in pending:

                request_card(
                    item,
                    token,
                    mode
                )

    with history_tab:

        if not history:

            st.caption("No previous requests.")

        else:

            for item in history:

                history_card(item)

    st.divider()

    st.caption(
        "Requests expire after 30 minutes. "
        "Message sending is simulated only."
    )