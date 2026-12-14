import json
import os
import sys

from mistralai.client import Mistral

COUNTRY_FACTS_PROMPT = (
    "Give me facts about France. Respond as JSON with exactly these keys: "
    "capital (string), population_millions (number), currency (string), "
    "official_language (string)."
)


def main() -> None:
    api_key = os.environ.get("MISTRAL_API_KEY")
    if not api_key:
        sys.exit("MISTRAL_API_KEY is not set. Run: export MISTRAL_API_KEY='your-api-key'")

    client = Mistral(api_key=api_key)

    response = client.chat.complete(
        model="mistral-small-latest",
        messages=[{"role": "user", "content": COUNTRY_FACTS_PROMPT}],
        response_format={"type": "json_object"},
    )

    facts = json.loads(response.choices[0].message.content)
    for key, value in facts.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
