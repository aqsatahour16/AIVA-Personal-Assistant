import json
from config import (
    TOKEN_BUDGET,
    MAX_TURNS,
    MAX_OUTPUT_TOKENS
)


class BudgetExceeded(Exception):
    pass


class Budget:

    def __init__(self, token_limit=TOKEN_BUDGET,
                 turn_limit=MAX_TURNS):

        self.token_limit = token_limit
        self.turn_limit = turn_limit

        self.input_tokens = 0
        self.output_tokens = 0
        self.turns = 0

    @property
    def total_tokens(self):
        return self.input_tokens + self.output_tokens

    @property
    def remaining_tokens(self):
        return max(
            0, self.token_limit - self.total_tokens
        )

    # Conservative pre-call token estimate

    def estimate_tokens(self, messages, tools=None):
        content = json.dumps(
            {
                "messages": messages,
                "tools": tools or []
            },
            ensure_ascii=False
        )

        return (
            len(content.encode("utf-8")) // 3
            + 256
             + 16 * len(messages)
        )    

    # Check budget before calling the model

    def reserve(self, messages, tools=None,
                output_limit=MAX_OUTPUT_TOKENS):

        if self.turns >= self.turn_limit:
            raise BudgetExceeded(
                "Maximum agent turns reached."
            )

        estimated_input = self.estimate_tokens(
            messages, tools
        )

        required = estimated_input + output_limit

        if required > self.remaining_tokens:
            raise BudgetExceeded(
                "Insufficient token budget for the next call."
            )

        self.turns += 1

        return output_limit

    # Record actual model token usage

    def charge(self, input_tokens, output_tokens):

        self.input_tokens += input_tokens
        self.output_tokens += output_tokens

        if self.total_tokens > self.token_limit:
            raise BudgetExceeded(
                "Actual token usage exceeded the budget."
            )

    # Generate usage statistics

    def summary(self):

        return {
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.total_tokens,
            "remaining_tokens": self.remaining_tokens,
            "token_limit": self.token_limit,
            "turns_used": self.turns,
            "maximum_turns": self.turn_limit
        }


# Basic budget test

if __name__ == "__main__":

    budget = Budget()

    messages = [
        {
            "role": "user",
            "content": "Plan my day."
        }
    ]

    budget.reserve(messages)
    budget.charge(120, 80)

    print("\nAIVA - Context Control")
    print("-" * 40)

    print(json.dumps(budget.summary(), indent=4))

    print("-" * 40)
    print("Budget test completed successfully.")