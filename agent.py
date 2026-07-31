from agent_tools import (
    list_tracked_items,
    get_price_history,
    calculate_price_change,
)
from openai import OpenAI
import json

client = OpenAI()
TOOLS = {
    "list_tracked_items": list_tracked_items,
    "get_price_history": get_price_history,
    "calculate_price_change": calculate_price_change,
}

OPENAI_TOOLS = [
    {
        "type": "function",
        "name": "list_tracked_items",
        "description": (
            "List all items currently being tracked, including their "
            "IDs, names, current prices, URLs, and statuses."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
        },
        "strict": True,
    },

    {
        "type": "function",
        "name": "get_price_history",
        "description": (
            "Get all recorded prices for a specific tracked item, "
            "ordered from newest to oldest."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "item_id": {
                    "type": "integer",
                    "description": (
                        "The database ID of the tracked item."
                    ),
                }
            },
            "required": ["item_id"],
            "additionalProperties": False,
        },
        "strict": True,
    },

    {
        "type": "function",
        "name": "calculate_price_change",
        "description": (
            "Calculate the price change for a specific tracked item "
            "using one of several comparison methods."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "item_id": {
                    "type": "integer",
                    "description": (
                        "The database ID of the tracked item."
                    ),
                },
                "comparison": {
                    "type": "string",
                    "enum": [
                        "overall",
                        "distinct",
                        "previous",
                    ],
                    "description": (
                        "'overall' compares the oldest and newest prices; "
                        "'distinct' compares the two most recent different "
                        "prices; 'previous' compares the two most recent "
                        "recorded prices."
                    ),
                },
            },
            "required": [
                "item_id",
                "comparison",
            ],
            "additionalProperties": False,
        },
        "strict": True,
    },
]

AGENT_INSTRUCTIONS = """
You are an assistant for a clothing price-tracking application.

Use the provided tools whenever the user asks about tracked products,
prices, price history, or price changes.

Never invent an item, price, percentage, or database result.
Base factual answers about tracked items only on tool outputs.

If a tool returns an error, clearly explain the error to the user.
If an item ID is required but the user did not provide one, ask for it.

"""

def run_agent(user_message: str, input_items: list) -> str:
    """
    Send one user message to the LLM, execute any requested tools,
    and return the LLM's final text response.
    """
    input_items.append(
        {
                "role": "user",
                "content": user_message,
        }
    )

    # Limit the number of tool-calling rounds in case something goes wrong.
    for _ in range(5):
        response = client.responses.create(
            model="gpt-5-mini",
            instructions=AGENT_INSTRUCTIONS,
            tools=OPENAI_TOOLS,
            input=input_items,
            parallel_tool_calls=False,
        )

        # Preserve everything the model returned, including its tool call.
        input_items += response.output

        function_calls = [
            item
            for item in response.output
            if item.type == "function_call"
        ]

        # No function call means the model has produced its final answer.
        if not function_calls:
            return response.output_text

        for function_call in function_calls:
            tool_name = function_call.name

            try:
                tool_arguments = json.loads(function_call.arguments)

                if tool_name not in TOOLS:
                    tool_result = {
                        "error": f"Unknown tool: {tool_name}"
                    }
                else:
                    tool_function = TOOLS[tool_name]

                    # Example:
                    # {"item_id": 3}
                    # becomes:
                    # tool_function(item_id=3)
                    tool_result = tool_function(**tool_arguments)

            except json.JSONDecodeError:
                tool_result = {
                    "error": "The tool arguments were not valid JSON."
                }

            except TypeError as error:
                tool_result = {
                    "error": f"Invalid tool arguments: {error}"
                }

            except Exception as error:
                tool_result = {
                    "error": f"The tool failed: {error}"
                }

            # Give the Python function's result back to the LLM.
            input_items.append(
                {
                    "type": "function_call_output",
                    "call_id": function_call.call_id,
                    "output": json.dumps(tool_result, default=str),
                }
            )

    return "The agent used too many tool-calling steps and stopped."


def main() -> None:
    print("Price Tracker Agent")
    print("Type 'quit' to stop.\n")
    input_items = []
    while True:

        user_message = input("You: ").strip()

        if user_message.lower() in {"quit", "exit"}:
            print("Agent: Goodbye!")
            break

        if not user_message:
            continue

        try:
            answer = run_agent(user_message, input_items)
            print(f"Agent: {answer}\n")

        except Exception as error:
            print(f"Agent error: {error}\n")


if __name__ == "__main__":
    main()
    
