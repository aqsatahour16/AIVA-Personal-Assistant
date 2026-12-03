import json
import time
from calendar_input import event_draft, revise_draft, event_command, clean

from agent import run_agent

from memory import (
    create_session,
    save_message,
    get_history,
    search_memory,
    list_sessions,
    get_memories,
    save_approved_memory,
    clear_conversation,
    delete_memory
)

from guardrails import (
    check_input,
    check_tool_result
)


# Conversation settings

MAX_CONTEXT_MESSAGES = 6
MAX_CONTEXT_CHARS = 3200
MAX_RELEVANT_MEMORIES = 3


class AIVAConversation:

    def __init__(self, mode="demo", session_id=None):

        if mode not in {"demo", "personal", "professor"}:
            raise ValueError("Invalid operating mode.")

        self.mode = mode

        if session_id is not None:

            available_sessions = list_sessions(mode)

            if not any(
                session["session_id"] == session_id
                for session in available_sessions
            ):
                raise ValueError("Session not found.")

        self.session_id = session_id or create_session()


    # Retrieve conversation history


    def history(self):

        from memory import get_full_history

        return get_full_history(
            self.session_id,
            self.mode
        )


    # Retrieve relevant approved memories

    def recall(self, query):

        return search_memory(
            query,
            mode=self.mode,
            limit=MAX_RELEVANT_MEMORIES
        )


    # Prepare safe memory context

    def build_context(self, query):

        context = {
            "conversation_history": [],
            "relevant_memories": []
        }

        for message in get_history(
            self.session_id,
            self.mode,
            limit=MAX_CONTEXT_MESSAGES
        ):

            checked = check_tool_result(
                message["content"]
            )

            if checked["allowed"]:

                context["conversation_history"].append({
                    "role": message["role"],
                    "content": checked["text"][:600]
                })

        if clean(query).lower() in {"what do you remember about me", "what are my saved memories"}:
            memories = {"matches": get_memories(self.mode)[:MAX_RELEVANT_MEMORIES]}
        else:
            memories = self.recall(query)

        for memory in memories["matches"]:

            checked = check_tool_result(
                memory["content"]
            )

            if checked["allowed"]:

                context["relevant_memories"].append({
                    "category": memory["category"],
                    "content": checked["text"][:250],
                    "source": memory["source"]
                })

        # Keep memory context within its size limit

        while len(
            json.dumps(context, ensure_ascii=False)
        ) > MAX_CONTEXT_CHARS:

            if context["conversation_history"]:

                context["conversation_history"].pop(0)

            elif context["relevant_memories"]:

                context["relevant_memories"].pop()

            else:
                break

        return context


    # Process a conversation message

    def chat(self, user_input, token=None):

        checked = check_input(user_input)

        if not checked["allowed"]:

            self._conversation_pending = None
            self._event_draft = None
            self._memory_pending = None

            return run_agent(
                user_input,
                mode=self.mode
            )

        safe_input = checked["text"]


        from hitl import (
            list_pending,
            approve_request,
            deny_request
        )

        from approval_ui import can_manage_approvals

        import time

        started = time.perf_counter()

        import re

        decision = safe_input.strip().lower()

        decision = re.sub(
            r"[^a-z0-9' ]",
            " ",
            decision
        )

        decision = " ".join(decision.split())
        decision = decision.removeprefix("aiva ")
        decision = decision.removesuffix(" aiva")

        accept = decision in {
            "yes",
            "yes please",
            "yes approve it",
            "yes please approve it",
            "yes go ahead",
            "yes do it",
            "yes that's correct",
            "yes that is correct",
            "that's correct",
            "yes add it",
            "yes please add it",
            "yes confirm",
            "sure go ahead",
            "go ahead please",
            "approve",
            "approve it",
            "confirm",
            "go ahead"
        }

        reject = decision in {
            "no",
            "no thanks",
            "no cancel it",
            "never mind",
            "don't add it",
            "no don't approve",
            "reject",
            "deny",
            "don't approve"
        }

        previous = getattr(
            self,
            "_conversation_pending",
            None
        )

        result = None
        from auth import has_permission
        from guardrails import check_output

        # Explicit long-term memory confirmation is a trusted UI operation,
        # not an instruction that the model can execute from retrieved history.
        memory_pending = getattr(self, "_memory_pending", None)
        self._memory_pending = None
        memory_permission = "manage_professor_memory" if self.mode == "professor" else "manage_memory"
        memory_allowed = bool(token and self.mode in {"personal", "professor"}
                              and has_permission(token, "view_" + self.mode)
                              and has_permission(token, memory_permission))
        memory_match = re.fullmatch(r"remember(?: that)?\s+(.+)", clean(safe_input), re.I)
        if memory_pending and (accept or reject):
            valid = (memory_allowed and memory_pending["session"] == self.session_id
                     and memory_pending["token"] == token and memory_pending["mode"] == self.mode
                     and time.monotonic() < memory_pending["expires"])
            if valid and accept:
                saved = save_approved_memory("preference", memory_pending["content"], self.mode)
                answer, status = "Saved to your approved memories.", "memory_saved"
                sources = ["memory:" + saved["memory_id"]]
            else:
                answer, status = ("Okay, I did not save that memory.", "memory_denied") if valid else ("That memory request is no longer available.", "no_active_request")
                sources = []
            result = {"answer": answer, "mode": self.mode, "execution_path": "human_confirmation", "stop_reason": status, "tools_called": [], "sources": sources, "memory_sources": sources, "pending_requests": [], "usage": {"total_tokens": 0}, "elapsed_seconds": round(time.perf_counter()-started,3)}
        elif memory_match and memory_allowed:
            content = memory_match[1].strip()
            # Reject private-owner requests in visitor mode rather than saving them.
            unsafe_owner = self.mode == "professor" and re.search(r"\b(?:owner|creator|aqsa)\b", content, re.I)
            if len(content) <= 1000 and not unsafe_owner and check_tool_result(content)["allowed"]:
                self._memory_pending = {"session": self.session_id, "mode": self.mode, "token": token, "expires": time.monotonic()+1800, "content": content}
                answer, status = "Save this memory: " + content + "? Confirm this change?", "memory_approval_pending"
            else:
                answer, status = "I cannot save that memory. Please enter a short preference for this workspace.", "clarification_required"
            result = {"answer": check_output(answer)["text"], "mode": self.mode, "execution_path": "human_confirmation", "stop_reason": status, "tools_called": [], "sources": [], "memory_sources": [], "pending_requests": [], "usage": {"total_tokens": 0}, "elapsed_seconds": round(time.perf_counter()-started,3)}
        elif memory_match:
            result = {"answer": "Saving memories requires an authenticated Personal or Professor workspace.", "mode": self.mode, "execution_path": "human_confirmation", "stop_reason": "access_denied", "tools_called": [], "sources": [], "memory_sources": [], "pending_requests": [], "usage": {"total_tokens": 0}, "elapsed_seconds": round(time.perf_counter()-started,3)}
        if result is not None:
            self._conversation_pending = None
            self._event_draft = None

        # Confirmation is tied to one request and session.
        # Never approve a request identified by the model.

        if result is not None:
            pass
        elif (accept or reject) and previous:

            self._conversation_pending = None
            self._event_draft = None

            answer = "That request is no longer available."

            status = "not available"
            calls = []

            if (
                previous["session"] == self.session_id
                and previous["mode"] == self.mode
                and previous["token"] == token
                and can_manage_approvals(token, self.mode)
            ):

                request_id = previous["request_id"]

                current = [
                    item
                    for item in list_pending(self.mode)
                    if item["id"] == request_id
                ]

                if len(current) == 1:

                    if accept:

                        outcome = approve_request(
                            request_id,
                            self.mode
                        )

                        calls = ["approve_request"]

                    else:

                        outcome = deny_request(
                            request_id,
                            self.mode
                        )

                        calls = ["deny_request"]

                    status = outcome["status"]

                    if (
                        status == "executed"
                        and outcome.get("records_changed") is True
                    ):

                        answer = (
                            "Done! "
                            + outcome["message"]
                        )

                    elif status == "executed":

                        answer = outcome.get(
                            "message",
                            "The approved operation finished."
                        )

                    elif status == "denied":

                        answer = "Okay, nothing changed."

                    else:

                        answer = outcome.get(
                            "message",
                            "I couldn't complete that change."
                        )

            from guardrails import check_output

            result = {
                "answer": check_output(answer)["text"],
                "mode": self.mode,
                "execution_path": "human_confirmation",
                "stop_reason": status,
                "tools_called": calls,
                "sources": [],
                "memory_sources": [],
                "pending_requests": [],
                "usage": {"total_tokens": 0},
                "elapsed_seconds": round(
                    time.perf_counter() - started, 3
                )
            }

        else:

            # An unrelated message invalidates the quick
            # confirmation context, not the Approval Center.

            self._conversation_pending = None

            explicit_approval = decision in {
                "approve",
                "approve it",
                "yes approve it",
                "yes please approve it",
                "confirm"
            }

            if reject and getattr(self, "_event_draft", None):
                self._event_draft = None
                result = {"answer": "Okay, I discarded the event draft. Nothing changed.", "mode": self.mode, "execution_path": "human_confirmation", "stop_reason": "denied", "tools_called": [], "sources": [], "memory_sources": [], "pending_requests": [], "usage": {"total_tokens": 0}, "elapsed_seconds": round(time.perf_counter()-started,3)}
            elif accept and getattr(self, "_event_draft", None):
                result = {"answer": "I still need the missing event date or times, or a different time if there was a conflict. Nothing has been added.", "mode": self.mode, "execution_path": "controlled_action", "stop_reason": "clarification_required", "tools_called": [], "sources": [], "memory_sources": [], "pending_requests": [], "usage": {"total_tokens": 0}, "elapsed_seconds": round(time.perf_counter()-started,3)}
            elif explicit_approval:

                result = {
                    "answer": (
                        "There is no active approval in this "
                        "conversation. Check Approval Center."
                    ),
                    "mode": self.mode,
                    "execution_path": "human_confirmation",
                    "stop_reason": "no_active_request",
                    "tools_called": [],
                    "sources": [],
                    "memory_sources": [],
                    "pending_requests": [],
                    "usage": {"total_tokens": 0},
                    "elapsed_seconds": round(
                        time.perf_counter() - started, 3
                    )
                }

            else:

                memory_context = self.build_context(safe_input)
                # Preserve only explicit user-provided calendar fields within this
                # authenticated session. Retrieved history cannot authorize actions.
                old_draft = getattr(self, "_event_draft", None)
                self._event_draft = None
                current_draft = None
                command_input = safe_input
                draft_allowed = bool(token and self.mode in {"personal", "professor"} and can_manage_approvals(token, self.mode))
                if draft_allowed:
                    try:
                        current_draft = event_draft(safe_input)
                        if current_draft is None and old_draft and (
                            old_draft["session"] == self.session_id and old_draft["mode"] == self.mode
                            and old_draft["token"] == token and time.monotonic() < old_draft["expires"]
                        ):
                            current_draft = revise_draft(old_draft["fields"], safe_input)
                            if current_draft and current_draft.get("date") and current_draft.get("start") and current_draft.get("end"):
                                command_input = event_command(current_draft)
                                # A revised proposal replaces only this session's prior request.
                                if previous and previous["session"] == self.session_id and previous["mode"] == self.mode and previous["token"] == token:
                                    deny_request(previous["request_id"], self.mode)
                            elif current_draft:
                                command_input = "Add " + current_draft["title"]
                                if current_draft.get("date"):
                                    command_input += " on " + current_draft["date"]
                                    if current_draft.get("start"):
                                        command_input += " at " + current_draft["start"]
                                else:
                                    command_input += " to my schedule"
                    except ValueError:
                        current_draft = None
                result = run_agent(command_input, mode=self.mode, memory_context=memory_context)
                if current_draft and result.get("execution_path") == "controlled_action" and result.get("stop_reason") in {"clarification_required", "schedule_conflict", "approval_pending"}:
                    self._event_draft = {"session": self.session_id, "mode": self.mode, "token": token, "expires": time.monotonic()+1800, "fields": current_draft}

            requests = result.get("pending_requests", [])

            if (
                len(requests) == 1
                and token
                and can_manage_approvals(token, self.mode)
            ):

                self._conversation_pending = {
                    "session": self.session_id,
                    "mode": self.mode,
                    "token": token,
                    "request_id": requests[0]["request_id"]
                }

        # Save conversation messages locally

        save_message(
            self.session_id,
            "user",
            safe_input,
            self.mode
        )

        save_message(
            self.session_id,
            "assistant",
            result["answer"],
            self.mode
        )

        result["session_id"] = self.session_id

        return result


    # Start a new conversation

    def new_chat(self):

        self._conversation_pending = None
        self._event_draft = None
        self._memory_pending = None

        self.session_id = create_session()

        return self.session_id


    # Retrieve available conversations

    def sessions(self):

        return list_sessions(self.mode)


    # Resume an existing conversation

    def resume_chat(self, session_id):

        self._conversation_pending = None
        self._event_draft = None
        self._memory_pending = None

        sessions = self.sessions()

        if not any(
            session["session_id"] == session_id
            for session in sessions
        ):
            raise ValueError("Session not found.")

        self.session_id = session_id

        return self.session_id


    # Retrieve approved long-term memories

    def memories(self):

        return get_memories(self.mode)


    # Clear current conversation

    def clear_chat(self):

        self._conversation_pending = None
        self._event_draft = None
        self._memory_pending = None

        return clear_conversation(
            self.session_id,
            self.mode
        )


# Interactive conversation interface

if __name__ == "__main__":

    conversation = AIVAConversation(mode="demo")

    print("\nAIVA - Conversation Mode")
    print("Be the DIVA, leave the rest to AIVA.")
    print("-" * 50)

    print("Session:", conversation.session_id)

    print("\nAvailable commands:")
    print("/history - View conversation history")
    print("/memories - View approved memories")
    print("/sessions - View saved conversations")
    print("/resume SESSION-ID - Resume conversation")
    print("/new - Start a new conversation")
    print("/exit - Close AIVA")

    print("-" * 50)

    while True:

        try:

            question = input("\nYou: ").strip()

            if not question:
                continue

            if question.lower() == "/exit":

                print(
                    "\nAIVA: Goodbye, Diva! "
                    "See you soon."
                )

                break

            if question.lower() == "/history":

                print(json.dumps(
                    conversation.history(),
                    indent=2
                ))

                continue

            if question.lower() == "/memories":

                print(json.dumps(
                    conversation.memories(),
                    indent=2
                ))

                continue

            if question.lower() == "/sessions":

                print(json.dumps(
                    conversation.sessions(),
                    indent=2
                ))

                continue

            if question.lower().startswith("/resume "):

                session_id = question.split(
                    maxsplit=1
                )[1].strip()

                try:

                    conversation.resume_chat(
                        session_id
                    )

                    print(
                        "Resumed session:",
                        conversation.session_id
                    )

                except ValueError:

                    print("Session not found.")

                continue

            if question.lower() == "/new":

                print(
                    "New session:",
                    conversation.new_chat()
                )

                continue

            result = conversation.chat(question)

            print("\nAIVA:")
            print(result["answer"])

            print(
                "\nTools called:",
                result["tools_called"]
            )

            print(
                "Retrieved memory sources:",
                result.get("memory_sources", [])
            )

            print(
                "Stop reason:",
                result["stop_reason"]
            )

            print(
                "Token usage:",
                result["usage"]["total_tokens"]
            )

            print(
                "Response time:",
                result["elapsed_seconds"],
                "seconds"
            )

        except KeyboardInterrupt:

            print("\nAIVA: Goodbye, Diva!")

            break

        except EOFError:

            break