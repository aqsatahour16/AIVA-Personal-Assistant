from tools import (
    get_profile,
    get_schedule,
    detect_conflicts,
    get_tasks,
    analyze_budget,
    simulate_purchase,
    simulate_missed_work,
    get_wellness,
    analyze_wellness,
    get_fitness_plan,
    get_travel_plan,
    analyze_trip_budget,
    get_packing_list,
    get_food_options
)

from rag import search_knowledge
from hitl import request_action, list_pending, deny_request, approve_request

TOOL_FUNCTIONS = {
    "get_profile": get_profile,
    "get_schedule": get_schedule,
    "detect_conflicts": detect_conflicts,
    "get_tasks": get_tasks,
    "analyze_budget": analyze_budget,
    "simulate_purchase": simulate_purchase,
    "simulate_missed_work": simulate_missed_work,
    "get_wellness": get_wellness,
    "analyze_wellness": analyze_wellness,
    "get_fitness_plan": get_fitness_plan,
    "get_travel_plan": get_travel_plan,
    "analyze_trip_budget": analyze_trip_budget,
    "get_packing_list": get_packing_list,
    "get_food_options": get_food_options,
    "search_knowledge": search_knowledge,
    "request_action": request_action,
    "list_pending": list_pending,
    "deny_request": deny_request,
    "approve_request": approve_request
}

TOOL_SPECS = [
    {
        "type": "function",
        "function": {
            "name": "get_profile",
            "description": "Retrieve saved user profile and preferences.",
            "parameters": {
                "type": "object",
                "properties": {
                    "mode": {
                        "type": "string",
                        "enum": ["demo", "personal", "professor"]
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_schedule",
            "description": "Retrieve scheduled events for a specific date.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target_date": {"type": "string"},
                    "mode": {
                        "type": "string",
                        "enum": ["demo", "personal", "professor"]
                    }
                },
                "required": ["target_date"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "detect_conflicts",
            "description": "Detect overlapping schedule conflicts for a date.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target_date": {"type": "string"},
                    "mode": {
                        "type": "string",
                        "enum": ["demo", "personal", "professor"]
                    }
                },
                "required": ["target_date"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_tasks",
            "description": "Retrieve saved tasks by status.",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": ["pending", "completed", "all"]
                    },
                    "mode": {
                        "type": "string",
                        "enum": ["demo", "personal", "professor"]
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_budget",
            "description": "Analyze monthly income, expenses and remaining balance.",
            "parameters": {
                "type": "object",
                "properties": {
                    "mode": {
                        "type": "string",
                        "enum": ["demo", "personal", "professor"]
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "simulate_purchase",
            "description": "Simulate whether a purchase fits the available budget.",
            "parameters": {
                "type": "object",
                "properties": {
                    "amount": {"type": "number"},
                    "item": {"type": "string"},
                    "mode": {
                        "type": "string",
                        "enum": ["demo", "personal", "professor"]
                    }
                },
                "required": ["amount"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "simulate_missed_work",
            "description": "Estimate budget impact from missing work hours.",
            "parameters": {
                "type": "object",
                "properties": {
                    "hours": {"type": "number"},
                    "mode": {
                        "type": "string",
                        "enum": ["demo", "personal", "professor"]
                    }
                },
                "required": ["hours"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_wellness",
            "description": "Retrieve stored wellness information.",
            "parameters": {
                "type": "object",
                "properties": {
                    "mode": {
                        "type": "string",
                        "enum": ["demo", "personal", "professor"]
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_wellness",
            "description": "Analyze sleep, hydration, energy and stress levels.",
            "parameters": {
                "type": "object",
                "properties": {
                    "mode": {
                        "type": "string",
                        "enum": ["demo", "personal", "professor"]
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_fitness_plan",
            "description": "Retrieve scheduled workouts and related wellness context.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target_date": {"type": "string"},
                    "mode": {
                        "type": "string",
                        "enum": ["demo", "personal", "professor"]
                    }
                },
                "required": ["target_date"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_travel_plan",
            "description": "Retrieve saved trip itinerary and travel context.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target_date": {
                        "type": ["string", "null"]
                    },
                    "mode": {
                        "type": "string",
                        "enum": ["demo", "personal", "professor"]
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_trip_budget",
            "description": "Analyze trip budget and remaining funds.",
            "parameters": {
                "type": "object",
                "properties": {
                    "trip_id": {"type": "string"},
                    "mode": {
                        "type": "string",
                        "enum": ["demo", "personal", "professor"]
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_packing_list",
            "description": "Retrieve packing checklist and completion percentage.",
            "parameters": {
                "type": "object",
                "properties": {
                    "mode": {
                        "type": "string",
                        "enum": ["demo", "personal", "professor"]
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_food_options",
            "description": "Retrieve saved food preferences and travel food options.",
            "parameters": {
                "type": "object",
                "properties": {
                    "mode": {
                        "type": "string",
                        "enum": ["demo", "personal", "professor"]
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_knowledge",
            "description": "Search AIVA knowledge documents with semantic retrieval.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "top_k": {"type": "integer"},
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "request_action",
            "description": "Create a human approval request before risky record-changing actions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string"},
                    "parameters": {"type": "object"},
                    "mode": {
                        "type": "string",
                        "enum": ["demo", "personal", "professor"]
                    }
                },
                "required": ["action", "parameters"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_pending",
            "description": "List pending human approval requests.",
            "parameters": {
                "type": "object",
                "properties": {
                    "mode": {
                        "type": "string",
                        "enum": ["demo", "personal", "professor"]
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "deny_request",
            "description": "Deny a pending human approval request.",
            "parameters": {
                "type": "object",
                "properties": {
                    "request_id": {"type": "string"},
                    "mode": {
                        "type": "string",
                        "enum": ["demo", "personal", "professor"]
                    }
                },
                "required": ["request_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "approve_request",
            "description": "Approve and execute a pending human approval request.",
            "parameters": {
                "type": "object",
                "properties": {
                    "request_id": {"type": "string"},
                    "mode": {
                        "type": "string",
                        "enum": ["demo", "personal", "professor"]
                    }
                },
                "required": ["request_id"]
            }
        }
    }
]
# Restrict tools that require direct human control

HUMAN_ONLY_TOOLS = {
    "approve_request",
    "deny_request"
}

for name in HUMAN_ONLY_TOOLS:
    TOOL_FUNCTIONS.pop(name, None)

TOOL_SPECS = [
    spec for spec in TOOL_SPECS
    if spec["function"]["name"] not in HUMAN_ONLY_TOOLS
]

# The application controls the operating mode,
# not the AI model.

for spec in TOOL_SPECS:

    parameters = spec["function"]["parameters"]

    parameters["properties"].pop("mode", None)
    parameters["additionalProperties"] = False


# Safe tool dispatcher

def dispatch_tool(name, arguments=None, mode="demo"):

    if mode not in {"demo", "personal", "professor"}:
        return {"error": "Invalid operating mode."}

    if name not in TOOL_FUNCTIONS:
        return {"error": "Unknown or restricted tool."}

    if arguments is None:
        arguments = {}

    if not isinstance(arguments, dict):
        return {"error": "Invalid tool arguments."}

    arguments = arguments.copy()

    if "mode" in arguments:
        return {
            "error": "AI cannot change operating mode."
        }

    try:

        if mode == "professor" and name == "search_knowledge":
            return {
                "status": "ERROR",
                "message": "Shared knowledge access is restricted."
            }

        if name == "search_knowledge":
            return TOOL_FUNCTIONS[name](**arguments)

        return TOOL_FUNCTIONS[name](
            **arguments,
            mode=mode
        )

    except Exception as error:

        return {
            "status": "ERROR",
            "tool": name,
            "error": type(error).__name__,
            "message": "Tool execution failed."
        }


if __name__ == "__main__":

    print("AIVA Secure Tool Registry")
    print("-" * 40)

    print(f"AI-accessible tools: {len(TOOL_FUNCTIONS)}")

    print(
        "Approval protection:",
        "PASS" if "approve_request" not in TOOL_FUNCTIONS
        else "FAIL"
    )

    print(
        "Denial protection:",
        "PASS" if "deny_request" not in TOOL_FUNCTIONS
        else "FAIL"
    )

    print(
        "Mode protection:",
        dispatch_tool(
            "get_profile",
            {"mode": "personal"}
        )
    )
