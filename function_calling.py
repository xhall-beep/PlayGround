import json
import os
import sys

from mistralai.client import Mistral

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get the current weather for a city.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "City name, e.g. Paris"},
                },
                "required": ["city"],
            },
        },
    }
]


def get_weather(city: str) -> str:
    return json.dumps({"city": city, "temperature_c": 18, "condition": "cloudy"})


def run_tool(name: str, arguments: str) -> str:
    if name == "get_weather":
        return get_weather(**json.loads(arguments))
    raise ValueError(f"unknown tool: {name}")


def main() -> None:
    api_key = os.environ.get("MISTRAL_API_KEY")
    if not api_key:
        sys.exit("MISTRAL_API_KEY is not set. Run: export MISTRAL_API_KEY='your-api-key'")

    client = Mistral(api_key=api_key)
    messages = [{"role": "user", "content": "What is the weather in Paris right now?"}]

    response = client.chat.complete(model="mistral-small-latest", messages=messages, tools=TOOLS)
    message = response.choices[0].message
    messages.append(message.model_dump())

    for tool_call in message.tool_calls or []:
        result = run_tool(tool_call.function.name, tool_call.function.arguments)
        messages.append(
            {
                "role": "tool",
                "name": tool_call.function.name,
                "content": result,
            }
        )

    if message.tool_calls:
        final = client.chat.complete(model="mistral-small-latest", messages=messages, tools=TOOLS)
        print(final.choices[0].message.content)
    else:
        print(message.content)


if __name__ == "__main__":
    main()
